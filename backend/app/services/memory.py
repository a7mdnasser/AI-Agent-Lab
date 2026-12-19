"""Conversation memory: per-session message history with a sliding window."""
from langchain_core.chat_history import InMemoryChatMessageHistory

_sessions: dict[str, InMemoryChatMessageHistory] = {}
MAX_MESSAGES = 12  # sliding window (6 turns)


def get_history(session_id: str) -> InMemoryChatMessageHistory:
    if session_id not in _sessions:
        _sessions[session_id] = InMemoryChatMessageHistory()
    return _sessions[session_id]


def window(session_id: str):
    return get_history(session_id).messages[-MAX_MESSAGES:]


def clear(session_id: str) -> None:
    _sessions.pop(session_id, None)
