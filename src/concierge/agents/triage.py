from __future__ import annotations
from .base import Agent
from ..enums import RequestType


class TriageAgent(Agent):
    name = "triage"
    tool_names: list[str] = []
    max_turns = 2
    system = (
        "You are a triage agent. Classify the member request into exactly ONE of these types: "
        + ", ".join(t.value for t in RequestType)
        + ". Respond with a single line in the form 'TYPE: <type>'. No tools, no extra text."
    )


def parse_triage_text(text: str | None) -> RequestType:
    if not text:
        return RequestType.general
    lower = text.lower()
    if "type:" in lower:
        after = lower.split("type:", 1)[1].strip()
        word = after.split()[0].strip(".,:;\"' ") if after else ""
        try:
            return RequestType(word)
        except ValueError:
            pass
    for t in RequestType:
        if t.value in lower:
            return t
    return RequestType.general
