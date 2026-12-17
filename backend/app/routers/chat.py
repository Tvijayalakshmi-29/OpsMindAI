"""Conversational AI Chat Assistant grounded in Hindsight memory and Groq."""

import json
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import asc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.db_models import ChatMessageRecord
from app.models.schemas import ChatRequest, ChatResponse, RecalledMemoryItem
from app.services.groq_client import GroqServiceError

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.get("/history")
async def get_chat_history(
    session_id: str = Query(default="default"),
    db: AsyncSession = Depends(get_db),
) -> List[dict]:
    rows = (
        await db.execute(
            select(ChatMessageRecord)
            .where(ChatMessageRecord.session_id == session_id)
            .order_by(asc(ChatMessageRecord.id))
            .limit(100)
        )
    ).scalars().all()

    history = []
    for r in rows:
        try:
            memories = [RecalledMemoryItem(**m).model_dump() for m in json.loads(r.recalled_memories_json or "[]")]
        except Exception:
            memories = []
        history.append(
            {
                "id": r.id,
                "session_id": r.session_id,
                "role": r.role,
                "content": r.content,
                "recalled_memories": memories,
                "hindsight_used": r.hindsight_used,
                "model_used": r.model_used,
                "created_at": r.created_at.isoformat(),
            }
        )
    return history


@router.post("", response_model=ChatResponse)
async def chat_endpoint(
    body: ChatRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    await request.app.state.rate_limiter.check(request)
    agent = request.app.state.agent

    user_rec = ChatMessageRecord(
        session_id=body.session_id,
        role="user",
        content=body.message.strip(),
    )
    db.add(user_rec)
    await db.commit()

    try:
        result = await agent.answer_chat_query(body.message.strip())
    except GroqServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    now = datetime.now(timezone.utc)
    assistant_rec = ChatMessageRecord(
        session_id=body.session_id,
        role="assistant",
        content=result["reply"],
        recalled_memories_json=json.dumps([m.model_dump() for m in result["recalled_memories"]]),
        hindsight_used=result["hindsight_used"],
        model_used=result["model_used"],
        created_at=now,
    )
    db.add(assistant_rec)
    await db.commit()

    return ChatResponse(
        session_id=body.session_id,
        reply=result["reply"],
        recalled_memories=result["recalled_memories"],
        reflection_summary=result.get("reflection_summary"),
        hindsight_used=result["hindsight_used"],
        hindsight_error=result.get("hindsight_error"),
        model_used=result["model_used"],
        created_at=now,
    )
