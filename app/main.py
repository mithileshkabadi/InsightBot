from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, model_validator

from app.graph.workflow import run_chat_graph
from core import chat_router
from core.config import get_settings
from core.llm_service import ollama_status
from core.pipeline import run_pipeline
from rag.rag_service import rag_status, rebuild_rag_index


app = FastAPI(title="Reusable Analytics Chatbot Platform")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class ChatRequest(BaseModel):
    message: str | None = Field(default=None, min_length=1)
    question: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def require_message_or_question(self):
        if not self.message and not self.question:
            raise ValueError("Either message or question is required.")
        return self

    def text(self):
        return self.message or self.question or ""


@app.get("/health")
def health():
    settings = get_settings()
    response = {"status": "ok", "domain": settings.domain}
    response.update(ollama_status(settings))
    response.update(rag_status(settings))
    return response


@app.post("/chat")
def chat(request: ChatRequest):
    graph_state = run_chat_graph(request.text())
    return graph_state.get(
        "response",
        {
            "answer": graph_state.get("final_answer", ""),
            "route": graph_state.get("route", "fallback"),
        },
    )


@app.get("/intents")
def intents():
    return chat_router.supported_intents()


@app.post("/pipeline/run")
def run_active_pipeline():
    return run_pipeline()


@app.post("/rag/rebuild")
def rebuild_rag():
    return rebuild_rag_index()


@app.get("/rag/status")
def get_rag_status():
    return rag_status()
