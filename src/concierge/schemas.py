from __future__ import annotations
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, ConfigDict


class MemberCreate(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    tier: str = "standard"
    preferences: dict[str, Any] = {}


class MemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    tier: str
    preferences: dict[str, Any]


class RequestCreate(BaseModel):
    member_id: str
    summary: str
    type: Optional[str] = None
    details: dict[str, Any] = {}


class RequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    member_id: str
    type: str
    state: str
    summary: str
    details: dict[str, Any]
    due_at: Optional[datetime] = None


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    request_id: str
    action_type: str
    proposed_action: dict[str, Any]
    agent_reasoning: Optional[str] = None
    status: str
    decided_by: Optional[str] = None
    decision_note: Optional[str] = None
    decided_at: Optional[datetime] = None


class DecideReview(BaseModel):
    approve: bool
    decided_by: str = "operator"
    note: Optional[str] = None
    edited_action: Optional[dict[str, Any]] = None
