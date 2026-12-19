"""FastAPI entrypoint."""
import shutil
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.services import memory, rag
from app.services.agent import run_agent
from app.services.llm import LLMConfigError
from app.services.schemas import ChatRequest, ChatResponse

app = FastAPI(title="AI Agents Lab", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    s = get_settings()
    return {
        "status": "ok",
        "provider": "ollama",
        "ollama_model": s.ollama_model,
        "embedding_model": s.embedding_model,
    }


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    try:
        return run_agent(req)
    except LLMConfigError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:  # noqa: BLE001
        msg = str(e)
        if "Connection" in msg or "refused" in msg:
            msg = "Cannot reach Ollama. Make sure `ollama serve` is running and the models are pulled."
        raise HTTPException(status_code=502, detail=msg)


@app.delete("/api/chat/{session_id}")
def reset_chat(session_id: str):
    memory.clear(session_id)
    return {"ok": True}


@app.get("/api/documents")
def documents():
    return {"documents": rag.list_sources()}


@app.post("/api/documents/upload")
async def upload(file: UploadFile = File(...)):
    s = get_settings()
    name = Path(file.filename or "").name
    if Path(name).suffix.lower() not in rag.SUPPORTED:
        raise HTTPException(400, "Supported types: PDF, TXT, MD")
    folder = Path(s.docs_dir)
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / name
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    try:
        n = rag.ingest_file(dest)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"Indexing failed: {e}")
    return {"name": name, "chunks": n}


@app.post("/api/documents/ingest-folder")
def ingest_folder():
    try:
        return {"ingested": rag.ingest_folder()}
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"Indexing failed: {e}")


@app.delete("/api/documents/{name}")
def delete_document(name: str):
    s = get_settings()
    rag.delete_source(name)
    p = Path(s.docs_dir) / Path(name).name
    if p.exists():
        p.unlink()
    return {"ok": True}
