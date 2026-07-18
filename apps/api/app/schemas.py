from typing import Literal

from pydantic import BaseModel, Field


RiskLevel = Literal["green", "yellow", "red", "out_of_scope"]


class HealthContext(BaseModel):
    age_range: str | None = None
    current_medications: list[str] = Field(default_factory=list, max_length=20)
    allergies: list[str] = Field(default_factory=list, max_length=20)
    kidney_note: str | None = Field(default=None, max_length=120)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    conversation_id: str | None = Field(default=None, max_length=80)
    use_health_profile: bool = False
    health_context: HealthContext | None = None


class SourceCard(BaseModel):
    id: str
    organization: str
    title: str
    url: str
    published_at: str
    scope: str


class ChatResponse(BaseModel):
    conversation_id: str
    risk: RiskLevel
    mode: Literal["faq", "rag", "refusal", "fallback"]
    answer: str
    rationale: str
    actions: list[str]
    seek_care: str | None = None
    sources: list[SourceCard] = Field(default_factory=list)
    suggested_questions: list[str] = Field(default_factory=list)
    latency_ms: float
    used_profile: bool = False


class KnowledgeStats(BaseModel):
    published: int
    reviewed: int
    capacity: int
    source_links_available_percent: float
