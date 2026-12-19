"""Initialize the Ollama language model."""

from langchain_ollama import ChatOllama

from config import MODEL_NAME, TEMPERATURE, OLLAMA_BASE_URL


def get_llm():
    """Create and return the language model."""

    llm = ChatOllama(
        model=MODEL_NAME,
        temperature=TEMPERATURE,
        base_url=OLLAMA_BASE_URL
    )

    return llm
