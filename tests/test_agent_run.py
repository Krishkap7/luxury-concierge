from concierge.services.orchestrator import process_request
from concierge.models import Request, AgentRun
from concierge.agents.model_client import ModelClient


def test_agent_run_logged(db, member, vendor):
    r = Request(member_id=member.id, summary="book Carbone for 2")
    db.add(r); db.commit(); db.refresh(r)
    process_request(db, r.id, client=ModelClient(api_key=""))

    runs = db.query(AgentRun).filter(AgentRun.request_id == r.id).all()
    # triage + specialist
    assert len(runs) >= 2
    for run in runs:
        assert run.transcript, "transcript should not be empty"
        assert run.model
        assert run.outcome in ("ok", "needs_review", "error")
        assert isinstance(run.latency_ms, int)
