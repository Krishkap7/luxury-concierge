from __future__ import annotations
from .base import Agent


class ReservationsAgent(Agent):
    name = "reservations"
    # Order matters: the stub picks the first unused review-capable tool.
    # place_booking is the canonical action for this specialist, so it comes first.
    tool_names = [
        "member_preference_read",
        "vendor_lookup",
        "vendor_note_append",
        "web_search",
        "web_fetch",
        "place_booking",
        "email_draft",
    ]
    max_turns = 6
    system = (
        "You are a luxury reservations specialist. Use the read-only tools to gather context "
        "(member preferences, vendor records, web search). To book a table, call place_booking — "
        "that creates a PROPOSAL for human review; nothing is actually booked. Do not promise the "
        "member anything. Propose precisely and stop."
    )
