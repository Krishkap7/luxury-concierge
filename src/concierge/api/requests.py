from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import Request as RequestModel
from ..schemas import RequestCreate, RequestOut
from ..services.orchestrator import process_request

router = APIRouter(prefix="/requests", tags=["requests"])


@router.post("", response_model=RequestOut)
def create_request(payload: RequestCreate, db: Session = Depends(get_session)):
    r = RequestModel(
        member_id=payload.member_id,
        summary=payload.summary,
        type=payload.type or "general",
        details=payload.details,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return r


@router.get("/{request_id}", response_model=RequestOut)
def get_request(request_id: str, db: Session = Depends(get_session)):
    r = db.get(RequestModel, request_id)
    if not r:
        raise HTTPException(404, "request not found")
    return r


@router.post("/{request_id}/process", response_model=RequestOut)
def process(request_id: str, db: Session = Depends(get_session)):
    try:
        return process_request(db, request_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
