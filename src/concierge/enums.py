import enum


class RequestType(str, enum.Enum):
    reservation = "reservation"
    gift = "gift"
    itinerary = "itinerary"
    vendor_outreach = "vendor_outreach"
    travel_logistics = "travel_logistics"
    household = "household"
    reconfirmation = "reconfirmation"
    general = "general"


class RequestState(str, enum.Enum):
    new = "new"
    triaged = "triaged"
    in_progress = "in_progress"
    needs_review = "needs_review"
    executing = "executing"
    done = "done"
    blocked = "blocked"
    cancelled = "cancelled"


class ReviewStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class ActionType(str, enum.Enum):
    send_email = "send_email"
    send_sms = "send_sms"
    place_booking = "place_booking"


class AgentOutcome(str, enum.Enum):
    ok = "ok"
    needs_review = "needs_review"
    error = "error"


class Tier(str, enum.Enum):
    standard = "standard"
    premier = "premier"
    private = "private"


class MessageDirection(str, enum.Enum):
    inbound = "inbound"
    outbound = "outbound"


class MessageChannel(str, enum.Enum):
    sms = "sms"
    email = "email"
    dashboard = "dashboard"
    system = "system"


class BookingStatus(str, enum.Enum):
    proposed = "proposed"
    confirmed = "confirmed"
    cancelled = "cancelled"
