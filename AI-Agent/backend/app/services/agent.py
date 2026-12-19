"""Agent orchestration with LangChain.

Pipeline (agentic patterns):
  1. ROUTER      - structured output decides: rag | tools | chat   (conditional routing)
  2. RAG branch  - rewrite query -> retrieve -> grounded answer
                   -> REFLECTION (structured output) -> optional re-retrieve + revise
  3. TOOLS branch- LangChain tool calling loop (calculator, time, list_documents)
  4. CHAT branch - plain conversational answer
Conversation memory is a sliding window per session.
"""
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from app.config import get_settings
from app.services import memory, prompts, rag
from app.services.llm import get_llm
from app.services.schemas import (
    ChatRequest,
    ChatResponse,
    Reflection,
    RouteDecision,
    Source,
    TraceStep,
)
from app.services.tools import TOOLS, TOOLS_BY_NAME

MAX_TOOL_ROUNDS = 3


def _safe_structured(llm, schema, messages, fallback):
    """Structured output with graceful fallback (small local models can fail)."""
    try:
        return llm.with_structured_output(schema).invoke(messages)
    except Exception:  # noqa: BLE001
        return fallback


def _route(
    llm,
    history,
    question: str,
    trace: list[TraceStep],
    retrieved_docs=None,
) -> RouteDecision:
    """Choose a route using the question AND evidence retrieved from documents."""
    has_docs = bool(rag.list_sources())
    # Only strong pre-retrieval matches should make RAG the fallback.
    # An uploaded file existing in the knowledge base is not, by itself,
    # evidence that it is relevant to the current question.
    has_relevant_docs = bool(retrieved_docs)
    fallback = RouteDecision(
        route="rag" if has_relevant_docs else "chat",
        reason="relevant document matches found" if has_relevant_docs else "no sufficiently relevant document matches",
    )

    excerpts = "\n\n".join(
        f"[Document excerpt {i + 1}] {doc.metadata.get('source', 'unknown')}:\n"
        f"{doc.page_content[:1000]}"
        for i, doc in enumerate((retrieved_docs or [])[:3])
    )
    routing_question = (
        f"USER QUESTION:\n{question}\n\n"
        f"RETRIEVED DOCUMENT EXCERPTS:\n{excerpts or 'No document excerpts were retrieved.'}\n\n"
        "Routing rule: if these excerpts contain information relevant to the question, "
        "you MUST choose 'rag'. Choose 'tools' only when the user explicitly needs a "
        "calculation, current time/date, or document listing. Choose 'chat' for "
        "greetings and unrelated general conversation."
    )
    msgs = [
        SystemMessage(content=prompts.ROUTER_SYSTEM),
        *history,
        HumanMessage(content=routing_question),
    ]
    decision = _safe_structured(llm, RouteDecision, msgs, fallback)
    if decision is None:
        decision = fallback

    # Retrieval evidence is the gate for RAG. A model-selected RAG route must
    # fall back to chat when no chunks passed the relevance checks. This avoids
    # answering general questions from unrelated documents.
    if not has_relevant_docs and decision.route == "rag":
        decision = RouteDecision(
            route="chat",
            reason="no sufficiently relevant document evidence; using general chat",
        )
    elif has_relevant_docs and decision.route == "chat":
        decision = RouteDecision(
            route="rag",
            reason="retrieved document excerpts are relevant to the question",
        )

    trace.append(TraceStep(step="route", detail=f"{decision.route} - {decision.reason}"))
    return decision


def _rewrite_query(llm, history, question: str) -> str:
    if not history:
        return question
    prompt = ChatPromptTemplate.from_messages(
        [("system", prompts.REWRITE_SYSTEM), MessagesPlaceholder("history"), ("human", "{q}")]
    )
    try:
        out = (prompt | llm | StrOutputParser()).invoke({"history": history, "q": question})
        return out.strip() or question
    except Exception:  # noqa: BLE001
        return question


def _answer_rag(llm, history, question: str, context: str) -> str:
    prompt = ChatPromptTemplate.from_messages(
        [("system", prompts.RAG_SYSTEM), MessagesPlaceholder("history"), ("human", "{q}")]
    )
    return (prompt | llm | StrOutputParser()).invoke(
        {"context": context, "history": history, "q": question}
    )


def _run_rag(llm, history, question: str, trace: list[TraceStep], prefetched_docs=None):
    query = _rewrite_query(llm, history, question)
    trace.append(TraceStep(step="rewrite", detail=query))

    # Reuse the initial retrieval when query rewriting did not change the question.
    if prefetched_docs is not None and query.strip() == question.strip():
        docs = prefetched_docs
        retrieval_note = "reused pre-router results"
    else:
        docs = rag.retrieve(query)
        retrieval_note = "ChromaDB search"
    trace.append(
        TraceStep(step="retrieve", detail=f"{len(docs)} chunks from {retrieval_note}")
    )
    context = rag.format_context(docs)
    answer = _answer_rag(llm, history, question, context)
    trace.append(TraceStep(step="generate", detail="grounded answer drafted"))

    # --- Reflection loop (one pass) ---
    ref = _safe_structured(
        llm,
        Reflection,
        [
            SystemMessage(content=prompts.REFLECT_SYSTEM),
            HumanMessage(
                content=f"QUESTION:\n{question}\n\nCONTEXT:\n{context}\n\nANSWER:\n{answer}"
            ),
        ],
        Reflection(grounded=True, complete=True),
    ) or Reflection(grounded=True, complete=True)
    trace.append(
        TraceStep(
            step="reflect",
            detail=f"grounded={ref.grounded}, complete={ref.complete}"
            + (f", issues={'; '.join(ref.issues)}" if ref.issues else ""),
        )
    )

    if not ref.grounded or not ref.complete:
        if ref.improved_query:
            docs = rag.retrieve(ref.improved_query, k=6)
            context = rag.format_context(docs)
            trace.append(TraceStep(step="re-retrieve", detail=ref.improved_query))
        revise = ChatPromptTemplate.from_messages(
            [("system", prompts.REVISE_SYSTEM), ("human", "Question: {q}\n\nDraft answer:\n{a}")]
        )
        answer = (revise | llm | StrOutputParser()).invoke(
            {
                "context": context,
                "issues": "; ".join(ref.issues) or "unsupported claims",
                "q": question,
                "a": answer,
            }
        )
        trace.append(TraceStep(step="revise", detail="answer rewritten from context"))

    sources = [
        Source(
            index=i + 1,
            source=d.metadata.get("source", "?"),
            snippet=d.page_content[:220].replace("\n", " "),
        )
        for i, d in enumerate(docs)
    ]
    return answer, sources, ref.grounded


def _run_tools(llm, history, question: str, trace: list[TraceStep]) -> str:
    bound = llm.bind_tools(TOOLS)
    messages = [SystemMessage(content=prompts.TOOLS_SYSTEM), *history, HumanMessage(content=question)]
    for _ in range(MAX_TOOL_ROUNDS):
        ai: AIMessage = bound.invoke(messages)
        messages.append(ai)
        if not ai.tool_calls:
            return ai.content if isinstance(ai.content, str) else str(ai.content)
        for call in ai.tool_calls:
            tool = TOOLS_BY_NAME.get(call["name"])
            result = tool.invoke(call["args"]) if tool else f"Unknown tool {call['name']}"
            trace.append(TraceStep(step="tool", detail=f"{call['name']}({call['args']}) -> {result}"))
            messages.append(ToolMessage(content=str(result), tool_call_id=call["id"]))
    final = llm.invoke(messages)
    return final.content if isinstance(final.content, str) else str(final.content)


def _run_chat(llm, history, question: str) -> str:
    prompt = ChatPromptTemplate.from_messages(
        [("system", prompts.CHAT_SYSTEM), MessagesPlaceholder("history"), ("human", "{q}")]
    )
    return (prompt | llm | StrOutputParser()).invoke({"history": history, "q": question})


def run_agent(req: ChatRequest) -> ChatResponse:
    trace: list[TraceStep] = []
    s_provider = req.provider
    llm = get_llm(s_provider, req.temperature)
    provider_name = "ollama"

    history = memory.window(req.session_id)

    # Retrieve before routing so the router can see what the uploaded files contain.
    # This is skipped when the knowledge base is empty.
    prefetched_docs = rag.retrieve_relevant(req.message) if rag.list_sources() else []
    if rag.list_sources():
        trace.append(
            TraceStep(
                step="pre-retrieve",
                detail=(
                    f"{len(prefetched_docs)} relevant chunks passed the similarity threshold"
                    if prefetched_docs
                    else "no chunks passed the similarity threshold; RAG will not be forced"
                ),
            )
        )
    decision = _route(llm, history, req.message, trace, prefetched_docs)

    sources: list[Source] = []
    grounded = None

    if decision.route == "rag":
        if not rag.list_sources():
            answer = "I don't have any documents yet. Upload a PDF, TXT or MD file in the Documents panel and ask again."
            trace.append(TraceStep(step="guard", detail="knowledge base is empty"))
        else:
            answer, sources, grounded = _run_rag(
                llm, history, req.message, trace, prefetched_docs=prefetched_docs
            )
    elif decision.route == "tools":
        answer = _run_tools(llm, history, req.message, trace)
    else:
        answer = _run_chat(llm, history, req.message)

    h = memory.get_history(req.session_id)
    h.add_user_message(req.message)
    h.add_ai_message(answer)

    return ChatResponse(
        answer=answer,
        route=decision.route,
        sources=sources,
        trace=trace,
        provider=provider_name,
        grounded=grounded,
    )
