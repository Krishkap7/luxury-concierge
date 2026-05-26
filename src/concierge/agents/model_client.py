"""ModelClient — thin wrapper over Anthropic Messages API, plus a deterministic
stub mode triggered by an empty ANTHROPIC_API_KEY.

Stub mode rules:
  - If the agent has any unused review-capable tools, emit a tool_use for the
    first one (so the human-review path is exercised end-to-end).
  - Otherwise return a final text block. For triage-style prompts (no tools),
    classify the user message via keyword rules into a RequestType.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

from ..config import settings


@dataclass
class StubBlock:
    type: str
    id: str | None = None
    name: str | None = None
    input: dict | None = None
    text: str | None = None

    def model_dump(self) -> dict:
        if self.type == "tool_use":
            return {"type": "tool_use", "id": self.id, "name": self.name, "input": self.input or {}}
        return {"type": "text", "text": self.text or ""}


@dataclass
class StubUsage:
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass
class StubResponse:
    stop_reason: str
    content: list[StubBlock]
    usage: StubUsage = field(default_factory=StubUsage)


# Rough placeholder pricing (USD per million tokens). Update as needed.
PRICE_PER_MTOK: dict[str, tuple[float, float]] = {
    "default": (3.0, 15.0),
}


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    inp, outp = PRICE_PER_MTOK.get(model, PRICE_PER_MTOK["default"])
    return round((input_tokens / 1_000_000) * inp + (output_tokens / 1_000_000) * outp, 6)


class ModelClient:
    def __init__(self, api_key: str | None = None):
        # api_key=None -> read from settings; api_key="" -> explicit stub.
        key = settings.anthropic_api_key if api_key is None else api_key
        self.stub = not key
        self._client = None
        if not self.stub:
            from anthropic import Anthropic
            self._client = Anthropic(api_key=key)

    def messages_create(self, model, system, tools, messages, max_tokens: int = 1024):
        if not self.stub:
            kwargs: dict[str, Any] = {"model": model, "messages": messages, "max_tokens": max_tokens}
            if system:
                kwargs["system"] = system
            if tools:
                kwargs["tools"] = [t.to_anthropic() for t in tools]
            return self._client.messages.create(**kwargs)
        return self._stub_response(tools or [], messages)

    # ----- stub implementation -----

    def _stub_response(self, tools, messages) -> StubResponse:
        used: set[str] = set()
        for m in messages:
            content = m.get("content") if isinstance(m, dict) else None
            if isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        used.add(block.get("name"))

        review_tools = [t for t in tools if t.requires_review and t.name not in used]
        if review_tools:
            t = review_tools[0]
            return StubResponse(
                stop_reason="tool_use",
                content=[StubBlock(
                    type="tool_use",
                    id=f"stub_{t.name}",
                    name=t.name,
                    input=self._stub_input_for(t.name, messages),
                )],
                usage=StubUsage(input_tokens=120, output_tokens=40),
            )

        first_user = ""
        for m in messages:
            if m.get("role") == "user":
                c = m.get("content")
                if isinstance(c, str):
                    first_user = c
                    break
        return StubResponse(
            stop_reason="end_turn",
            content=[StubBlock(type="text", text=self._stub_text_for(first_user))],
            usage=StubUsage(input_tokens=80, output_tokens=20),
        )

    def _stub_input_for(self, tool_name: str, messages) -> dict:
        last_user = ""
        for m in messages:
            if m.get("role") == "user" and isinstance(m.get("content"), str):
                last_user = m["content"]
        if tool_name == "place_booking":
            return {
                "vendor_name": "Carbone",
                "description": "Reservation per member request",
                "party_size": 2,
                "notes": last_user[:200],
                "reasoning": "[stub] Deterministic booking proposal.",
            }
        if tool_name == "email_draft":
            return {
                "to": "vendor@example.com",
                "subject": "On behalf of a member",
                "body": last_user[:300],
                "reasoning": "[stub] Draft email per member request.",
            }
        if tool_name == "sms_draft":
            return {
                "to": "+10000000000",
                "body": last_user[:160],
                "reasoning": "[stub] Draft sms per member request.",
            }
        return {}

    def _stub_text_for(self, user_text: str) -> str:
        from ..enums import RequestType
        text = (user_text or "").lower()
        rules: list[tuple[tuple[str, ...], RequestType]] = [
            (("book a table", "reservation", "restaurant", "dinner", "lunch", "table at"), RequestType.reservation),
            (("gift", "present", "send flowers", "birthday"), RequestType.gift),
            (("itinerary", "trip plan", "weekend in", "things to do"), RequestType.itinerary),
            (("flight", "private jet", "car service", "transfer", "drive to"), RequestType.travel_logistics),
            (("plumber", "housekeeper", "household", "home repair"), RequestType.household),
            (("reconfirm", "please confirm"), RequestType.reconfirmation),
            (("introduce", "outreach", "reach out"), RequestType.vendor_outreach),
        ]
        for keywords, t in rules:
            if any(k in text for k in keywords):
                return f"TYPE: {t.value}"
        return f"TYPE: {RequestType.general.value}"
