"""Local-only FastAPI interface for the documented RAG pipeline."""
import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator
from .retrieval import BM25, load_documents
from .generation import LocalModel
from .service import answer_question

ROOT = Path(__file__).resolve().parents[1]

class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=500)

    @field_validator("question")
    @classmethod
    def clean(cls, value):
        if not value.strip():
            raise ValueError("Enter a question.")
        return value.strip()

def create_app(retriever=None, model=None):
    index = retriever or BM25(load_documents())
    app = FastAPI(title="AskFYEO RAG Demo", version="1.0")
    @app.get("/api/health")
    def health():
        return {"model_configured": model is not None, "retriever": type(index).__name__, "synthetic_data": True}
    @app.post("/api/ask")
    def ask(request: Question):
        return answer_question(request.question, index, model)
    app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
    return app

def from_env():
    url = os.getenv("ASKFYEO_LLM_URL")
    model = LocalModel(url, os.getenv("ASKFYEO_MODEL", "local-model")) if url else None
    path = os.getenv("ASKFYEO_EMBEDDING_MODEL")
    if path:
        from .semantic import ChromaIndex
        index = ChromaIndex(load_documents(), path)
    else:
        index = BM25(load_documents())
    return create_app(index, model)

app = from_env()
