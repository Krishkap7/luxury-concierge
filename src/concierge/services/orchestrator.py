"""Pipeline entrypoint. Synchronous now; written so it can become a background
job body later (just call process_request from a worker)."""
from __future__ import annotations

from ..models import Request, Review
from ..enums import RequestType, RequestState, ReviewStatus
from ..agents import TriageAgent, parse_triage_text, specialist_for, ModelClient


def process_request(db, request_id: str, client: ModelClient | None = None) -> Request:
    request = db.get(Request, request_id)
    if not request:
        raise ValueError(f"Request {request_id} not found")
    client = client or ModelClient()

    # Triage if new + untyped.
    if request.state == RequestState.new.value:
        if request.type in (None, "", RequestType.general.value):
            triage = TriageAgent(db, request, client=client)
            tr = triage.run()
            request.type = parse_triage_text(tr.final_text).value
        request.state = RequestState.triaged.value
        db.add(request)
        db.commit()

    # Run specialist.
    agent_cls = specialist_for(RequestType(request.type))
    agent = agent_cls(db, request, client=client)
    result = agent.run()

    # Materialize proposals into Review rows.
    for p in result.proposals:
        db.add(Review(
            request_id=request.id,
            action_type=p.action_type,
            proposed_action=p.proposed_action,
            agent_reasoning=p.reasoning,
            status=ReviewStatus.pending.value,
        ))

    if result.proposals:
        request.state = RequestState.needs_review.value
    else:
        request.state = RequestState.in_progress.value

    db.add(request)
    db.commit()
    db.refresh(request)
    return request
