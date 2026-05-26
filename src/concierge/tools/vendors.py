from __future__ import annotations
from datetime import datetime

from .registry import tool
from ..models import Vendor


@tool(
    name="vendor_lookup",
    description="Find vendors by (partial) name or category. Returns up to 10 matches.",
    parameters={
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "category": {"type": "string"},
        },
        "required": [],
    },
)
def vendor_lookup(args: dict, ctx):
    q = ctx.db.query(Vendor)
    if args.get("name"):
        q = q.filter(Vendor.name.ilike(f"%{args['name']}%"))
    if args.get("category"):
        q = q.filter(Vendor.category.ilike(f"%{args['category']}%"))
    vendors = q.limit(10).all()
    return {
        "vendors": [
            {
                "id": v.id,
                "name": v.name,
                "category": v.category,
                "location": v.location,
                "contact_email": v.contact_email,
                "contact_phone": v.contact_phone,
                "notes": v.notes,
            }
            for v in vendors
        ]
    }


@tool(
    name="vendor_note_append",
    description="Append a dated note to a vendor's notes blob. Use to capture what's learned about them.",
    parameters={
        "type": "object",
        "properties": {
            "vendor_id": {"type": "string"},
            "note": {"type": "string"},
        },
        "required": ["vendor_id", "note"],
    },
)
def vendor_note_append(args: dict, ctx):
    vendor = ctx.db.get(Vendor, args["vendor_id"])
    if not vendor:
        return {"error": "vendor not found"}
    notes = dict(vendor.notes or {})
    log = list(notes.get("log", []))
    log.append({"at": datetime.utcnow().isoformat(), "note": args["note"]})
    notes["log"] = log
    vendor.notes = notes
    ctx.db.add(vendor)
    ctx.db.commit()
    return {"ok": True}
