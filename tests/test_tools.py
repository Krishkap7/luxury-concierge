from concierge.tools import registry as tool_registry


class _Ctx:
    def __init__(self, db, member=None, request=None):
        self.db = db
        self.member = member
        self.request = request


def test_place_booking_returns_proposal_not_action(db):
    tool = tool_registry.get("place_booking")
    assert tool.requires_review

    result = tool.call(
        {"vendor_name": "Carbone", "description": "Friday 8pm for 2",
         "party_size": 2, "reasoning": "test"},
        ctx=_Ctx(db),
    )
    assert result["action_type"] == "place_booking"
    assert result["proposed_action"]["vendor_name"] == "Carbone"

    from concierge.models import Booking
    assert db.query(Booking).count() == 0, "place_booking must NOT execute"


def test_email_draft_returns_proposal(db):
    tool = tool_registry.get("email_draft")
    assert tool.requires_review
    result = tool.call(
        {"to": "x@y.com", "subject": "hi", "body": "test", "reasoning": "t"},
        ctx=_Ctx(db),
    )
    assert result["action_type"] == "send_email"
    assert result["proposed_action"]["subject"] == "hi"
