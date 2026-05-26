from __future__ import annotations
from .registry import tool


@tool(
    name="member_preference_read",
    description="Read the active member's preferences blob.",
    parameters={"type": "object", "properties": {}, "required": []},
)
def member_preference_read(args: dict, ctx):
    member = ctx.member
    return {"member_id": member.id, "preferences": dict(member.preferences or {})}


@tool(
    name="member_preference_write",
    description=(
        "Append a key/value to the member's preferences. "
        "Use sparingly for durable facts (allergies, favorites, schedules)."
    ),
    parameters={
        "type": "object",
        "properties": {
            "key": {"type": "string"},
            "value": {},
        },
        "required": ["key", "value"],
    },
)
def member_preference_write(args: dict, ctx):
    member = ctx.member
    prefs = dict(member.preferences or {})
    prefs[args["key"]] = args["value"]
    member.preferences = prefs
    ctx.db.add(member)
    ctx.db.commit()
    return {"ok": True, "preferences": prefs}
