"""SQLAlchemy ORM models for incident metadata and chat logs."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class IncidentRecord(Base):
    """Local metadata record for an analyzed incident (Hindsight remains primary AI memory)."""

    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    service_name: Mapped[str] = mapped_column(String(120), default="unknown-service")
    deployment_version: Mapped[str] = mapped_column(String(80), default="unknown")
    raw_logs_sanitized: Mapped[str] = mapped_column(Text, nullable=False)
    error_category: Mapped[str] = mapped_column(String(100), default="Uncategorized")
    severity: Mapped[str] = mapped_column(String(20), default="medium")
    ai_diagnosis: Mapped[str] = mapped_column(Text, nullable=False)
    root_cause: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_score: Mapped[int] = mapped_column(Integer, default=50)
    confidence_explanation: Mapped[str] = mapped_column(Text, default="")
    recommended_steps_json: Mapped[str] = mapped_column(Text, default="[]")
    similar_incidents_json: Mapped[str] = mapped_column(Text, default="[]")
    historical_facts_json: Mapped[str] = mapped_column(Text, default="[]")
    new_hypotheses_json: Mapped[str] = mapped_column(Text, default="[]")
    actual_resolution: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resolution_status: Mapped[str] = mapped_column(String(30), default="open")
    solution_worked: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    engineer_feedback: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    hindsight_memory_stored: Mapped[bool] = mapped_column(Boolean, default=False)
    hindsight_document_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    hindsight_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    model_used: Mapped[str] = mapped_column(String(100), default="openai/gpt-oss-120b")
    is_synthetic_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    resolution_time_minutes: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class ChatMessageRecord(Base):
    """Stores UI chat turns for operator continuity; Hindsight powers memory retrieval."""

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(64), default="default", index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    recalled_memories_json: Mapped[str] = mapped_column(Text, default="[]")
    hindsight_used: Mapped[bool] = mapped_column(Boolean, default=False)
    model_used: Mapped[str] = mapped_column(String(100), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
