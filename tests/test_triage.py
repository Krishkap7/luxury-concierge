from concierge.agents.triage import TriageAgent, parse_triage_text
from concierge.agents.model_client import ModelClient
from concierge.enums import RequestType
from concierge.models import Request


def test_triage_classifies_reservation(db, member):
    r = Request(member_id=member.id, summary="book a table at Carbone for 2 on Friday")
    db.add(r); db.commit(); db.refresh(r)
    result = TriageAgent(db, r, client=ModelClient(api_key="")).run()
    assert parse_triage_text(result.final_text) == RequestType.reservation


def test_triage_falls_back_to_general(db, member):
    r = Request(member_id=member.id, summary="random unclassifiable noise xyzzy")
    db.add(r); db.commit(); db.refresh(r)
    result = TriageAgent(db, r, client=ModelClient(api_key="")).run()
    assert parse_triage_text(result.final_text) == RequestType.general
