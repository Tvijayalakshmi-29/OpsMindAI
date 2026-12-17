"""Pydantic schemas for OpsMind AI API contracts and agent tool calls."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


SeverityLevel = Literal["critical", "high", "medium", "low"]
ResolutionStatus = Literal["open", "investigating", "resolved", "failed"]


class RecommendedStep(BaseModel):
    step: str = Field(..., min_length=1)
    rationale: str = Field(default="")
    requires_human_approval: bool = Field(default=True)
    command_hint: Optional[str] = Field(default=None)


class RecalledMemoryItem(BaseModel):
    memory_id: Optional[str] = None
    text: str
    memory_type: str = "world"
    context: Optional[str] = None
    occurred_at: Optional[str] = None
    source_chunk: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class IncidentAnalyzeRequest(BaseModel):
    logs: str = Field(..., min_length=10, max_length=100_000)
    service_name: str = Field(default="unknown-service", max_length=120)
    deployment_version: str = Field(default="unknown", max_length=80)
    title: Optional[str] = Field(default=None, max_length=255)
    is_synthetic_demo: bool = Field(default=False)

    @field_validator("logs")
    @classmethod
    def validate_logs_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Incident logs cannot be empty or whitespace only.")
        return value


class IncidentAnalysisPayload(BaseModel):
    """Structured output schema validated from Groq agent workflow."""

    title: str
    error_category: str
    severity: SeverityLevel
    ai_diagnosis: str
    root_cause: str
    confidence_score: int = Field(..., ge=0, le=100)
    confidence_explanation: str
    recommended_steps: List[RecommendedStep] = Field(default_factory=list)
    historical_facts: List[str] = Field(default_factory=list)
    new_hypotheses: List[str] = Field(default_factory=list)


class IncidentResponse(BaseModel):
    id: str
    title: str
    service_name: str
    deployment_version: str
    raw_logs_sanitized: str
    error_category: str
    severity: SeverityLevel
    ai_diagnosis: str
    root_cause: str
    confidence_score: int
    confidence_explanation: str
    recommended_steps: List[RecommendedStep]
    similar_incidents: List[RecalledMemoryItem]
    historical_facts: List[str]
    new_hypotheses: List[str]
    actual_resolution: Optional[str] = None
    resolution_status: ResolutionStatus
    solution_worked: Optional[bool] = None
    engineer_feedback: Optional[str] = None
    hindsight_memory_stored: bool
    hindsight_document_id: Optional[str] = None
    hindsight_error: Optional[str] = None
    model_used: str
    is_synthetic_demo: bool
    resolution_time_minutes: Optional[float] = None
    redactions_applied: int = 0
    tool_trace: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: datetime
    resolved_at: Optional[datetime] = None


class IncidentFeedbackRequest(BaseModel):
    solution_worked: bool
    actual_resolution: str = Field(..., min_length=5, max_length=5000)
    engineer_feedback: str = Field(default="", max_length=5000)
    resolution_time_minutes: Optional[float] = Field(default=None, ge=0.0, le=100_000.0)


class MemoryComparisonRequest(BaseModel):
    logs: str = Field(..., min_length=10, max_length=100_000)
    service_name: str = Field(default="unknown-service", max_length=120)
    deployment_version: str = Field(default="unknown", max_length=80)


class MemoryComparisonSide(BaseModel):
    diagnosis: str
    root_cause: str
    severity: SeverityLevel
    confidence_score: int
    confidence_explanation: str
    recommended_steps: List[RecommendedStep]
    historical_facts: List[str]
    new_hypotheses: List[str]
    model_used: str


class MemoryComparisonResponse(BaseModel):
    without_hindsight: MemoryComparisonSide
    with_hindsight: MemoryComparisonSide
    retrieved_memory_count: int
    recalled_memories: List[RecalledMemoryItem]
    historical_outcomes: List[Dict[str, Any]]
    memory_influence_explanation: str
    hindsight_connected: bool
    hindsight_error: Optional[str] = None


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=2, max_length=4000)
    session_id: str = Field(default="default", max_length=64)


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    recalled_memories: List[RecalledMemoryItem]
    reflection_summary: Optional[str] = None
    hindsight_used: bool
    hindsight_error: Optional[str] = None
    model_used: str
    created_at: datetime


class MemoryRecallRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    budget: Literal["low", "mid", "high"] = "mid"
    types: Optional[List[str]] = None


class MemoryReflectRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    budget: Literal["low", "mid", "high"] = "mid"
    context: Optional[str] = None


class DemoScenarioInfo(BaseModel):
    key: str
    step_number: int
    title: str
    service_name: str
    deployment_version: str
    expected_learning_behavior: str
    suggested_confirmed_resolution: str
    logs: str
    is_synthetic_demo: bool = True


class HealthStatusResponse(BaseModel):
    status: Literal["healthy", "degraded"]
    app_name: str
    groq_configured: bool
    groq_primary_model: str
    groq_fallback_model: str
    hindsight_configured: bool
    hindsight_connected: bool
    hindsight_bank_id: str
    hindsight_api_url: str
    hindsight_error: Optional[str] = None
    database_connected: bool
