from fastapi import APIRouter, Depends, Request as FastApiRequest, HTTPException
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import Member, Request as RequestModel, Message
from ..enums import MessageDirection, MessageChannel

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/sms")
async def twilio_sms(req: FastApiRequest, db: Session = Depends(get_session)):
    # TODO: verify X-Twilio-Signature against TWILIO_AUTH_TOKEN + the request URL/body
    # before trusting any field on this payload.
    form = await req.form()
    from_number = form.get("From")
    body = (form.get("Body") or "").strip()
    if not from_number:
        raise HTTPException(400, "missing From")

    member = db.query(Member).filter(Member.phone == from_number).first()
    if not member:
        raise HTTPException(404, "no member matches that phone")

    request_row = RequestModel(member_id=member.id, summary=body, type="general")
    db.add(request_row)
    db.commit()
    db.refresh(request_row)

    db.add(Message(
        member_id=member.id,
        request_id=request_row.id,
        direction=MessageDirection.inbound.value,
        channel=MessageChannel.sms.value,
        body=body,
        meta={"from": from_number},
    ))
    db.commit()
    return {"request_id": request_row.id}
