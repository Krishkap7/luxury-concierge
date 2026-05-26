"""Proposal tools — never execute. They return a structured proposal that the
orchestrator turns into a Review row. Only an approved Review triggers real I/O.
"""
from __future__ import annotations
from .registry import tool


@tool(
    name="email_draft",
    description=(
        "Draft an email to a contact (vendor, member, third party). "
        "REQUIRES HUMAN REVIEW — this returns a proposal only; nothing is sent."
    ),
    parameters={
        "type": "object",
        "properties": {
            "to": {"type": "string"},
            "subject": {"type": "string"},
            "body": {"type": "string"},
            "reasoning": {"type": "string", "description": "Why this email; what you expect to happen."},
        },
        "required": ["to", "subject", "body"],
    },
    requires_review=True,
)
def email_draft(args: dict, ctx):
    return {
        "action_type": "send_email",
        "proposed_action": {
            "to": args["to"],
            "subject": args["subject"],
            "body": args["body"],
        },
        "reasoning": args.get("reasoning", ""),
    }


@tool(
    name="sms_draft",
    description="Draft an SMS. REQUIRES HUMAN REVIEW — proposal only.",
    parameters={
        "type": "object",
        "properties": {
            "to": {"type": "string"},
            "body": {"type": "string"},
            "reasoning": {"type": "string"},
        },
        "required": ["to", "body"],
    },
    requires_review=True,
)
def sms_draft(args: dict, ctx):
    return {
        "action_type": "send_sms",
        "proposed_action": {"to": args["to"], "body": args["body"]},
        "reasoning": args.get("reasoning", ""),
    }


@tool(
    name="place_booking",
    description=(
        "Propose a booking with a vendor (reservation, hotel room, etc). "
        "REQUIRES HUMAN REVIEW — nothing is placed without approval."
    ),
    parameters={
        "type": "object",
        "properties": {
            "vendor_id": {"type": "string"},
            "vendor_name": {"type": "string"},
            "description": {"type": "string"},
            "starts_at": {"type": "string", "description": "ISO 8601 timestamp"},
            "party_size": {"type": "integer"},
            "notes": {"type": "string"},
            "reasoning": {"type": "string"},
        },
        "required": ["description"],
    },
    requires_review=True,
)
def place_booking(args: dict, ctx):
    return {
        "action_type": "place_booking",
        "proposed_action": {
            "vendor_id": args.get("vendor_id"),
            "vendor_name": args.get("vendor_name"),
            "description": args["description"],
            "starts_at": args.get("starts_at"),
            "party_size": args.get("party_size"),
            "notes": args.get("notes"),
        },
        "reasoning": args.get("reasoning", ""),
    }
