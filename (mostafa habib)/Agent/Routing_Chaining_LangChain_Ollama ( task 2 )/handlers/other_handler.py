"""General-purpose handler using a single-step chain."""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from llm import get_llm


llm = get_llm()

parser = StrOutputParser()


# Single Step: Generate a direct answer

other_prompt = ChatPromptTemplate.from_template(
    """
    You are a helpful AI assistant.

    Answer the user's question clearly and accurately.

    If you do not know the answer, say so instead of inventing information.

    User Question:
    {user_input}
    """
)


other_chain = other_prompt | llm | parser


def handle_other(user_input: str) -> str:
    """Handle general requests outside travel and support."""

    return other_chain.invoke(
        {"user_input": user_input}
    )
