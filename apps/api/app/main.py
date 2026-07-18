from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.answering import answer
from app.config import get_settings
from app.knowledge import ITEMS
from app.schemas import ChatRequest, ChatResponse, KnowledgeStats


settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Request-ID"],
)


@app.get("/health/live")
async def health_live() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready")
async def health_ready() -> dict[str, str]:
    return {"status": "ready", "knowledge": str(len(ITEMS)), "provider": settings.llm_provider}


@app.get("/api/knowledge/stats", response_model=KnowledgeStats)
async def knowledge_stats() -> KnowledgeStats:
    return KnowledgeStats(
        published=len(ITEMS),
        reviewed=len(ITEMS),
        capacity=500_000,
        source_links_available_percent=100.0,
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    return await answer(request, settings)
