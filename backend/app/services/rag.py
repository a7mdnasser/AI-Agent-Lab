"""RAG pipeline: load -> chunk -> embed -> index (ChromaDB) -> retrieve."""
from pathlib import Path

from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_settings
from app.services.llm import get_embeddings

SUPPORTED = {".pdf", ".txt", ".md"}
COLLECTION = "lab_docs"

_store: Chroma | None = None


def get_store() -> Chroma:
    global _store
    if _store is None:
        s = get_settings()
        _store = Chroma(
            collection_name=COLLECTION,
            embedding_function=get_embeddings(),
            persist_directory=s.chroma_dir,
        )
    return _store


def load_file(path: Path) -> list[Document]:
    ext = path.suffix.lower()
    if ext == ".pdf":
        docs = PyPDFLoader(str(path)).load()
    elif ext in {".txt", ".md"}:
        docs = TextLoader(str(path), encoding="utf-8", autodetect_encoding=True).load()
    else:
        raise ValueError(f"Unsupported file type: {ext}")
    for d in docs:
        d.metadata["source"] = path.name
    return docs


def chunk(docs: list[Document]) -> list[Document]:
    s = get_settings()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=s.chunk_size,
        chunk_overlap=s.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(docs)
    for i, c in enumerate(chunks):
        c.metadata["chunk_id"] = i
    return chunks


def ingest_file(path: Path) -> int:
    """Index a single file. Replaces previous chunks of the same file."""
    store = get_store()
    delete_source(path.name)
    chunks = chunk(load_file(path))
    if not chunks:
        return 0
    store.add_documents(chunks)
    return len(chunks)


def ingest_folder() -> dict[str, int]:
    s = get_settings()
    folder = Path(s.docs_dir)
    folder.mkdir(parents=True, exist_ok=True)
    result = {}
    for p in sorted(folder.iterdir()):
        if p.suffix.lower() in SUPPORTED:
            result[p.name] = ingest_file(p)
    return result


def delete_source(name: str) -> None:
    store = get_store()
    store.delete(where={"source": name})


def list_sources() -> list[dict]:
    store = get_store()
    data = store.get(include=["metadatas"])
    counts: dict[str, int] = {}
    for m in data.get("metadatas", []):
        counts[m["source"]] = counts.get(m["source"], 0) + 1
    return [{"name": k, "chunks": v} for k, v in sorted(counts.items())]


def retrieve(query: str, k: int | None = None) -> list[Document]:
    s = get_settings()
    return get_store().similarity_search(query, k=k or s.top_k)


def _meaningful_terms(text: str) -> set[str]:
    """Extract simple content words for a lightweight lexical relevance check."""
    import re

    stop_words = {
        "what", "is", "are", "the", "a", "an", "of", "to", "for", "in",
        "on", "and", "or", "with", "how", "does", "do", "explain", "define",
        "tell", "me", "about", "please", "can", "you", "this", "that",
    }
    words = set(re.findall(r"[a-z0-9]+", text.lower()))
    return {word for word in words if len(word) > 2 and word not in stop_words}


def retrieve_relevant(
    query: str,
    k: int | None = None,
    min_score: float = 0.45,
    min_lexical_overlap: float = 0.25,
) -> list[Document]:
    """Return chunks that pass semantic AND lexical relevance checks.

    Semantic similarity alone can retrieve a plausible but unrelated chunk
    when the knowledge base contains only one topic. Requiring a small amount
    of meaningful term overlap prevents unrelated documents from forcing RAG.
    """
    s = get_settings()
    query_terms = _meaningful_terms(query)
    if not query_terms:
        return []

    results = get_store().similarity_search_with_relevance_scores(query, k=k or s.top_k)
    relevant = []
    for doc, score in results:
        if score < min_score:
            continue
        doc_terms = _meaningful_terms(doc.page_content)
        overlap = len(query_terms & doc_terms) / len(query_terms)
        if overlap >= min_lexical_overlap:
            relevant.append(doc)
    return relevant


def format_context(docs: list[Document]) -> str:
    if not docs:
        return "(no relevant context found)"
    return "\n\n".join(
        f"[{i + 1}] (source: {d.metadata.get('source', '?')})\n{d.page_content}"
        for i, d in enumerate(docs)
    )
