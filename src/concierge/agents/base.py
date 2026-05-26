"""Agent base — hand-rolled tool-use loop. Kept deliberately small (~150 lines).

Each run logs a single agent_run row with the full transcript, tokens, cost,
latency, and outcome — this is the eval corpus.
"""
from __future__ import annotations
import json
import time
from dataclasses import dataclass
from typing import Any

from ..tools import registry as tool_registry
from ..models import AgentRun, Member, Request
from ..enums import AgentOutcome
from .model_client import ModelClient, estimate_cost


@dataclass
class AgentContext:
    db: Any
    member: Member
    request: Request


@dataclass
class Proposal:
    action_type: str
    proposed_action: dict
    reasoning: str
    tool_name: str


@dataclass
class AgentResult:
    outcome: str
    final_text: str | None
    proposals: list[Proposal]
    run_id: str


def _block_to_dict(block) -> dict:
    if hasattr(block, "model_dump"):
        try:
            return block.model_dump()
        except Exception:
            pass
    if isinstance(block, dict):
        return block
    return {"type": "unknown", "value": str(block)}


class Agent:
    name: str = "base"
    model: str = "claude-sonnet-4-6"
    system: str = "You are a careful, discreet luxury concierge."
    tool_names: list[str] = []
    max_turns: int = 6

    def __init__(self, db, request: Request, client: ModelClient | None = None):
        self.db = db
        self.request = request
        self.member = db.get(Member, request.member_id)
        self.client = client or ModelClient()

    def initial_user_message(self) -> str:
        return f"Member request:\n{self.request.summary}"

    def context(self) -> AgentContext:
        return AgentContext(db=self.db, member=self.member, request=self.request)

    def run(self) -> AgentResult:
        start = time.time()
        tools = [tool_registry.get(name) for name in self.tool_names]
        messages: list[dict] = [{"role": "user", "content": self.initial_user_message()}]
        transcript: list[dict] = [messages[0]]
        in_tokens = 0
        out_tokens = 0
        outcome = AgentOutcome.ok.value
        proposals: list[Proposal] = []
        final_text: str | None = None

        try:
            for _ in range(self.max_turns):
                resp = self.client.messages_create(
                    model=self.model,
                    system=self.system,
                    tools=tools,
                    messages=messages,
                    max_tokens=1024,
                )
                in_tokens += getattr(resp.usage, "input_tokens", 0) or 0
                out_tokens += getattr(resp.usage, "output_tokens", 0) or 0

                assistant_blocks = [_block_to_dict(b) for b in resp.content]
                messages.append({"role": "assistant", "content": assistant_blocks})
                transcript.append({"role": "assistant", "content": assistant_blocks})

                if resp.stop_reason != "tool_use":
                    for b in resp.content:
                        if getattr(b, "type", None) == "text":
                            final_text = getattr(b, "text", None)
                    break

                tool_results: list[dict] = []
                paused = False
                for block in resp.content:
                    if getattr(block, "type", None) != "tool_use":
                        continue
                    tool = tool_registry.get(block.name)
                    args = dict(block.input or {}) if block.input else {}
                    try:
                        result = tool.call(args, ctx=self.context())
                    except Exception as e:
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": f"Error: {e}",
                            "is_error": True,
                        })
                        continue
                    if tool.requires_review:
                        proposals.append(Proposal(
                            action_type=result["action_type"],
                            proposed_action=result["proposed_action"],
                            reasoning=result.get("reasoning", ""),
                            tool_name=tool.name,
                        ))
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": "Proposal recorded. Stop and wait for human review.",
                        })
                        paused = True
                    else:
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result, default=str),
                        })

                messages.append({"role": "user", "content": tool_results})
                transcript.append({"role": "user", "content": tool_results})

                if paused:
                    outcome = AgentOutcome.needs_review.value
                    break
        except Exception as e:
            outcome = AgentOutcome.error.value
            final_text = f"agent error: {e}"

        latency_ms = int((time.time() - start) * 1000)
        cost = estimate_cost(self.model, in_tokens, out_tokens)

        run = AgentRun(
            request_id=self.request.id,
            agent_name=self.name,
            model=self.model,
            transcript=transcript,
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            cost_usd=cost,
            latency_ms=latency_ms,
            outcome=outcome,
        )
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return AgentResult(outcome=outcome, final_text=final_text, proposals=proposals, run_id=run.id)
