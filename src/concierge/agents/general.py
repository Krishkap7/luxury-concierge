from __future__ import annotations
from .base import Agent


class GeneralAgent(Agent):
    name = "general"
    tool_names = [
        "member_preference_read",
        "vendor_lookup",
        "web_search",
        "email_draft",
        "sms_draft",
    ]
    max_turns = 4
    system = (
        "You are a generalist concierge. Acknowledge the request, gather context with read-only "
        "tools, and propose any external action (email/sms) for human review. Never execute."
    )
