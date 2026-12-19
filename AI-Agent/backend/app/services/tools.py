"""Tools exposed to the agent via LangChain tool calling."""
import ast
import operator as op
from datetime import datetime

from langchain_core.tools import tool

from app.services import rag

_OPS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.Pow: op.pow,
    ast.Mod: op.mod,
    ast.USub: op.neg,
}


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("Unsupported expression")


@tool
def calculator(expression: str) -> str:
    """Evaluate a math expression such as '(12.5 * 4) / 3'. Supports + - * / ** %."""
    try:
        return str(_eval(ast.parse(expression, mode="eval").body))
    except Exception as e:  # noqa: BLE001
        return f"Error: {e}"


@tool
def current_time() -> str:
    """Return the current local date and time."""
    return datetime.now().strftime("%A, %d %B %Y, %H:%M")


@tool
def list_documents() -> str:
    """List the documents currently indexed in the knowledge base."""
    sources = rag.list_sources()
    if not sources:
        return "No documents are indexed yet."
    return "\n".join(f"- {s['name']} ({s['chunks']} chunks)" for s in sources)


TOOLS = [calculator, current_time, list_documents]
TOOLS_BY_NAME = {t.name: t for t in TOOLS}
