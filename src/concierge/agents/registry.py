"""RequestType -> Agent mapping.

Adding a new workflow = write a new specialist agent file, then add one line here.
"""
from __future__ import annotations
from ..enums import RequestType
from .reservations import ReservationsAgent
from .general import GeneralAgent

SPECIALISTS: dict[RequestType, type] = {
    RequestType.reservation: ReservationsAgent,
    # RequestType.gift: GiftAgent,                # TODO
    # RequestType.itinerary: ItineraryAgent,      # TODO
    # RequestType.vendor_outreach: OutreachAgent, # TODO
    # RequestType.travel_logistics: TravelAgent,  # TODO
    # RequestType.household: HouseholdAgent,      # TODO
    # RequestType.reconfirmation: ReconfirmAgent, # TODO
}


def specialist_for(request_type: RequestType) -> type:
    return SPECIALISTS.get(request_type, GeneralAgent)
