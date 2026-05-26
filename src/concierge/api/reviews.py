from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import Review
from ..schemas import ReviewOut, DecideReview
from ..services import reviews as reviews_svc

router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.get("", response_model=list[ReviewOut])
def list_pending(db: Session = Depends(get_session)):
    return reviews_svc.list_pending(db)


@router.get("/{review_id}", response_model=ReviewOut)
def get_review(review_id: str, db: Session = Depends(get_session)):
    r = db.get(Review, review_id)
    if not r:
        raise HTTPException(404, "not found")
    return r


@router.post("/{review_id}/decide", response_model=ReviewOut)
def decide(review_id: str, payload: DecideReview, db: Session = Depends(get_session)):
    try:
        return reviews_svc.decide(
            db, review_id,
            approve=payload.approve,
            decided_by=payload.decided_by,
            note=payload.note,
            edited_action=payload.edited_action,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
