"""Ollama-only LLM factory and local embeddings."""
from langchain_core.language_models.chat_models import BaseChatModel

from app.config import get_settings


class LLMConfigError(RuntimeError):
    pass


def get_llm(provider: str | None = None, temperature: float | None = None) -> BaseChatModel:
    """Create the configured local Ollama chat model.

    The provider argument is retained for API compatibility, but cloud providers
    are intentionally not supported.
    """
    s = get_settings()
    if provider and provider.lower() != "ollama":
        raise LLMConfigError("This project is configured for Ollama only.")

    from langchain_ollama import ChatOllama

    temp = s.temperature if temperature is None else temperature
    return ChatOllama(
        base_url=s.ollama_base_url,
        model=s.ollama_model,
        temperature=temp,
        num_predict=s.max_tokens,
    )


def get_embeddings():
    """Embeddings always use local Ollama nomic-embed-text."""
    from langchain_ollama import OllamaEmbeddings

    s = get_settings()
    return OllamaEmbeddings(base_url=s.ollama_base_url, model=s.embedding_model)
