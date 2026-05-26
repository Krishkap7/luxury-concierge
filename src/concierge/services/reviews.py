"""Review service — the ONLY path that triggers external execution.

Approval flow: pending -> request.executing -> _execute() -> approved -> request.done
Reject flow:    pending -> rejected; request.state -> in_progress.
"""
from __future__ import annotations
from datetime import datetime

from ..models import Review, Request, Booking, Message
from ..enums import (
    ReviewStatus, RequestState, ActionType,
    MessageDirection, MessageChannel, BookingStatus,
)


def list_pending(db):
    return (
        db.query(Review)
        .filter(Review.status == ReviewStatus.pending.value)
        .order_by(Review.created_at.asc())
        .all()
    )


def decide(
    db,
    review_id: str,
    approve: bool,
    decided_by: str = "operator",
    note: str | None = None,
    edited_action: dict | None = None,
) -> Review:
    review = db.get(Review, review_id)
    if not review:
        raise ValueError("review not found")
    if review.status != ReviewStatus.pending.value:
        raise ValueError(f"review already {review.status}")

    request = db.get(Request, review.request_id)

    if edited_action is not None:
        review.proposed_action = edited_action

    if not approve:
        review.status = ReviewStatus.rejected.value
        review.decided_by = decided_by
        review.decision_note = note
        review.decided_at = datetime.utcnow()
        # Return the request to in_progress so the operator can re-run or adjust.
        request.state = RequestState.in_progress.value
        db.add_all([review, request])
        db.commit()
        return review

    # Approved -> executing -> done
    request.state = RequestState.executing.value
    db.add(request)
    db.commit()

    _execute(db, review, request)

    review.status = ReviewStatus.approved.value
    review.decided_by = decided_by
    review.decision_note = note
    review.decided_at = datetime.utcnow()
    request.state = RequestState.done.value
    db.add_all([review, request])
    db.commit()
    return review


def _execute(db, review: Review, request: Request) -> None:
    """Stubbed executors. Writes outbound Message rows / a Booking row.
    TODO: wire real integrations (Postmark, Twilio, vendor APIs / OpenTable / Resy)."""
    action = review.proposed_action or {}
    if review.action_type == ActionType.send_email.value:
        # TODO: send via Postmark using settings.postmark_token
        db.add(Message(
            member_id=request.member_id,
            request_id=request.id,
            direction=MessageDirection.outbound.value,
            channel=MessageChannel.email.value,
            body=action.get("body", ""),
            meta={"to": action.get("to"), "subject": action.get("subject"), "review_id": review.id},
        ))
    elif review.action_type == ActionType.send_sms.value:
        # TODO: send via Twilio using settings.twilio_*
        db.add(Message(
            member_id=request.member_id,
            request_id=request.id,
            direction=MessageDirection.outbound.value,
            channel=MessageChannel.sms.value,
            body=action.get("body", ""),
            meta={"to": action.get("to"), "review_id": review.id},
        ))
    elif review.action_type == ActionType.place_booking.value:
        # TODO: integrate vendor APIs / OpenTable / Resy
        db.add(Booking(
            request_id=request.id,
            vendor_id=action.get("vendor_id"),
            description=action.get("description", "(no description)"),
            confirmation_ref=f"stub-{review.id[:8]}",
            status=BookingStatus.confirmed.value,
        ))
    db.commit()
