from concierge.services.orchestrator import process_request
from concierge.services import reviews as reviews_svc
from concierge.models import Request, Booking
from concierge.enums import RequestState, ReviewStatus
from concierge.agents.model_client import ModelClient


def test_full_lifecycle_approve(db, member, vendor):
    r = Request(member_id=member.id, summary="book a table at Carbone for 2 on Friday")
    db.add(r); db.commit(); db.refresh(r)
    process_request(db, r.id, client=ModelClient(api_key=""))
    db.refresh(r)

    assert r.type == "reservation"
    assert r.state == RequestState.needs_review.value

    pending = reviews_svc.list_pending(db)
    assert len(pending) >= 1
    review = pending[0]
    reviews_svc.decide(db, review.id, approve=True, decided_by="tester")
    db.refresh(r); db.refresh(review)

    assert review.status == ReviewStatus.approved.value
    assert r.state == RequestState.done.value
    bookings = db.query(Booking).filter(Booking.request_id == r.id).all()
    assert len(bookings) >= 1


def test_reject_returns_to_in_progress(db, member, vendor):
    r = Request(member_id=member.id, summary="book a table at Carbone for 2 tomorrow")
    db.add(r); db.commit(); db.refresh(r)
    process_request(db, r.id, client=ModelClient(api_key=""))

    pending = reviews_svc.list_pending(db)
    assert pending, "expected a pending review after processing"
    review = pending[0]

    reviews_svc.decide(db, review.id, approve=False, decided_by="tester", note="wrong vendor")
    db.refresh(r); db.refresh(review)

    assert review.status == ReviewStatus.rejected.value
    assert r.state == RequestState.in_progress.value
    remaining = reviews_svc.list_pending(db)
    assert review.id not in [x.id for x in remaining]
