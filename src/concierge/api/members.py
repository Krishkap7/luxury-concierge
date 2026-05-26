from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import Member
from ..schemas import MemberCreate, MemberOut

router = APIRouter(prefix="/members", tags=["members"])


@router.post("", response_model=MemberOut)
def create_member(payload: MemberCreate, db: Session = Depends(get_session)):
    m = Member(**payload.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@router.get("", response_model=list[MemberOut])
def list_members(db: Session = Depends(get_session)):
    return db.query(Member).all()


@router.get("/{member_id}", response_model=MemberOut)
def get_member(member_id: str, db: Session = Depends(get_session)):
    m = db.get(Member, member_id)
    if not m:
        raise HTTPException(404, "member not found")
    return m
