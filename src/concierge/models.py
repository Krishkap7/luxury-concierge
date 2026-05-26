from __future__ import annotations
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import String, JSON, ForeignKey, Integer, Float, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from .db import Base
from .enums import (
    RequestType, RequestState, ReviewStatus, AgentOutcome,
    Tier, MessageDirection, MessageChannel, BookingStatus,
)


# Portable JSON: JSONB on Postgres, JSON elsewhere.
JSONType = JSON().with_variant(JSONB(), "postgresql")


def new_uuid() -> str:
    return str(uuid.uuid4())


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


class Member(Base, TimestampMixin):
    __tablename__ = "member"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str | None] = mapped_column(String, nullable=True)
    phone: Mapped[str | None] = mapped_column(String, nullable=True)
    tier: Mapped[str] = mapped_column(String, default=Tier.standard.value, nullable=False)
    preferences: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)

    contacts = relationship("Contact", back_populates="member", cascade="all, delete-orphan")
    requests = relationship("Request", back_populates="member", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="member", cascade="all, delete-orphan")


class Contact(Base, TimestampMixin):
    __tablename__ = "contact"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    member_id: Mapped[str] = mapped_column(ForeignKey("member.id"), nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    relationship_to_member: Mapped[str | None] = mapped_column(String, nullable=True)
    email: Mapped[str | None] = mapped_column(String, nullable=True)
    phone: Mapped[str | None] = mapped_column(String, nullable=True)
    can_make_requests: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    member = relationship("Member", back_populates="contacts")


class Vendor(Base, TimestampMixin):
    __tablename__ = "vendor"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    category: Mapped[str | None] = mapped_column(String, nullable=True)
    location: Mapped[str | None] = mapped_column(String, nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String, nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String, nullable=True)
    notes: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)


class Request(Base, TimestampMixin):
    __tablename__ = "request"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    member_id: Mapped[str] = mapped_column(ForeignKey("member.id"), nullable=False)
    type: Mapped[str] = mapped_column(String, default=RequestType.general.value, nullable=False)
    state: Mapped[str] = mapped_column(String, default=RequestState.new.value, nullable=False)
    summary: Mapped[str] = mapped_column(String, nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    due_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    member = relationship("Member", back_populates="requests")
    agent_runs = relationship("AgentRun", back_populates="request", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="request", cascade="all, delete-orphan")
    bookings = relationship("Booking", back_populates="request", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="request")


class Booking(Base, TimestampMixin):
    __tablename__ = "booking"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    request_id: Mapped[str] = mapped_column(ForeignKey("request.id"), nullable=False)
    vendor_id: Mapped[str | None] = mapped_column(ForeignKey("vendor.id"), nullable=True)
    description: Mapped[str] = mapped_column(String, nullable=False)
    confirmation_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String, default=BookingStatus.proposed.value, nullable=False)

    request = relationship("Request", back_populates="bookings")
    vendor = relationship("Vendor")


class AgentRun(Base, TimestampMixin):
    __tablename__ = "agent_run"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    request_id: Mapped[str] = mapped_column(ForeignKey("request.id"), nullable=False)
    agent_name: Mapped[str] = mapped_column(String, nullable=False)
    model: Mapped[str] = mapped_column(String, nullable=False)
    transcript: Mapped[list] = mapped_column(JSONType, default=list, nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    outcome: Mapped[str] = mapped_column(String, default=AgentOutcome.ok.value, nullable=False)

    request = relationship("Request", back_populates="agent_runs")


class Review(Base, TimestampMixin):
    __tablename__ = "review"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    request_id: Mapped[str] = mapped_column(ForeignKey("request.id"), nullable=False)
    action_type: Mapped[str] = mapped_column(String, nullable=False)
    proposed_action: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    agent_reasoning: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, default=ReviewStatus.pending.value, nullable=False)
    decided_by: Mapped[str | None] = mapped_column(String, nullable=True)
    decision_note: Mapped[str | None] = mapped_column(String, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    request = relationship("Request", back_populates="reviews")


class Message(Base, TimestampMixin):
    __tablename__ = "message"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    member_id: Mapped[str] = mapped_column(ForeignKey("member.id"), nullable=False)
    request_id: Mapped[str | None] = mapped_column(ForeignKey("request.id"), nullable=True)
    direction: Mapped[str] = mapped_column(String, nullable=False)
    channel: Mapped[str] = mapped_column(String, nullable=False)
    body: Mapped[str] = mapped_column(String, nullable=False)
    meta: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)

    member = relationship("Member", back_populates="messages")
    request = relationship("Request", back_populates="messages")
