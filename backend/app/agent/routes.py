"""Authenticated streaming conversation endpoints."""

import json
import logging
import os
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from pydantic import BaseModel, ConfigDict, Field, model_validator
from starlette.responses import StreamingResponse

from app.agent.engine import Provider, Store, run_turn
from app.api.dependencies import CurrentUserId, DatabaseSession, bearer_scheme
from app.services.user_service import get_preferences

router = APIRouter(prefix="/genie", tags=["Genie"])
store = Store()
logger = logging.getLogger(__name__)


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["chat", "approve", "reject"] = "chat"
    message: str = Field(default="", max_length=4000)
    confirmation_id: UUID | None = None
    approval_stage: Literal[1, 2] | None = None

    @model_validator(mode="after")
    def check_action(self):
        if self.action == "chat" and (
            not self.message.strip() or self.confirmation_id or self.approval_stage
        ):
            raise ValueError("Chat requires a message only")
        if self.action != "chat" and (
            not self.confirmation_id
            or self.message
            or (self.action == "approve" and self.approval_stage is None)
        ):
            raise ValueError("Approval requires a confirmation ID only")
        return self


@router.post("/conversations", status_code=201)
async def create(uid: CurrentUserId):
    try:
        return {"conversation_id": store.create(str(uid))}
    except ValueError as exc:
        raise HTTPException(503, "Conversation capacity reached") from exc


@router.post("/conversations/{conversation_id}/turn")
async def turn(
    conversation_id: UUID,
    body: Turn,
    uid: CurrentUserId,
    db: DatabaseSession,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
):
    try:
        state = store.get(str(conversation_id), str(uid))
    except KeyError as exc:
        raise HTTPException(404, "Conversation not found") from exc
    profile = get_preferences(db, uid).model_dump(mode="json", exclude={"user_id"})
    token = credentials.credentials
    url = os.getenv("GENIE_MCP_URL", "http://127.0.0.1:8000/mcp")

    async def events():
        async with state.lock:
            try:
                async with (
                    streamablehttp_client(
                        url, headers={"Authorization": f"Bearer {token}"}
                    ) as (read, write, _),
                    ClientSession(read, write) as session,
                ):
                    await session.initialize()
                    async for event in run_turn(
                        state,
                        session,
                        Provider(),
                        profile,
                        body.message,
                        body.action,
                        str(body.confirmation_id) if body.confirmation_id else None,
                        body.approval_stage,
                    ):
                        yield "data: " + json.dumps(event, default=str) + "\n\n"
            except Exception as exc:  # noqa: BLE001 -- sanitize provider and transport failures
                logger.warning("Genie turn failed: %s", type(exc).__name__)
                state.pending = None
                yield 'data: {"type":"error","message":"Agent request failed. Check cart or order history before retrying."}\n\n'
            yield 'data: {"type":"done"}\n\n'

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
