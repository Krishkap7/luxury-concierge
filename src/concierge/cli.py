"""Phase 0 control panel — drive the whole loop from the terminal."""
from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from .db import SessionLocal, engine, Base
from . import models  # noqa: F401 ensure models register on metadata
from . import tools   # noqa: F401 ensure tools register
from .models import Member, Vendor, Request as RequestModel, Review, AgentRun, Booking
from .services.orchestrator import process_request
from .services import reviews as reviews_svc


app = typer.Typer(no_args_is_help=True, help="Luxury concierge control panel")
console = Console()


@app.command("init-db")
def init_db():
    """Create all tables on the configured DATABASE_URL (idempotent)."""
    Base.metadata.create_all(bind=engine)
    console.print("[green]ok[/green] tables created")


@app.command()
def seed():
    """Seed a demo member (Alex Rivera) + a demo vendor (Carbone)."""
    with SessionLocal() as db:
        member = db.query(Member).filter(Member.email == "alex@example.com").first()
        if not member:
            member = Member(
                name="Alex Rivera",
                email="alex@example.com",
                phone="+15551234567",
                tier="premier",
                preferences={"dietary": ["pescatarian"], "neighborhoods": ["West Village"]},
            )
            db.add(member)
        vendor = db.query(Vendor).filter(Vendor.name == "Carbone").first()
        if not vendor:
            vendor = Vendor(
                name="Carbone",
                category="restaurant",
                location="New York, NY",
                contact_email="reservations@carbone.example",
                contact_phone="+12125550100",
                notes={"log": []},
            )
            db.add(vendor)
        db.commit()
        db.refresh(member)
        db.refresh(vendor)
        console.print(f"[green]seeded[/green] member={member.id}  vendor={vendor.id}")


@app.command("member-add")
def member_add(
    name: str,
    email: str = typer.Option(None),
    phone: str = typer.Option(None),
    tier: str = "standard",
):
    with SessionLocal() as db:
        m = Member(name=name, email=email, phone=phone, tier=tier, preferences={})
        db.add(m)
        db.commit()
        db.refresh(m)
        console.print(f"[green]created[/green] {m.id}  {m.name}")


@app.command("request")
def request_cmd(member_id: str, text: str):
    """Create a request and immediately process it through the agent pipeline."""
    with SessionLocal() as db:
        member = _resolve_member(db, member_id)
        r = RequestModel(member_id=member.id, summary=text)
        db.add(r)
        db.commit()
        db.refresh(r)
        console.print(f"[cyan]created request[/cyan] {r.id}")
        process_request(db, r.id)
        db.refresh(r)
        console.print(Panel.fit(
            f"id: {r.id}\ntype: {r.type}\nstate: [bold]{r.state}[/bold]\nsummary: {r.summary}",
            title="request",
        ))


@app.command()
def reviews():
    """List pending reviews."""
    with SessionLocal() as db:
        pending = reviews_svc.list_pending(db)
        if not pending:
            console.print("[dim]no pending reviews[/dim]")
            return
        t = Table(title="pending reviews")
        t.add_column("id")
        t.add_column("request")
        t.add_column("action")
        t.add_column("summary")
        for r in pending:
            action = r.proposed_action or {}
            summary = action.get("description") or action.get("subject") or (action.get("body", "")[:60])
            t.add_row(r.id[:8], r.request_id[:8], r.action_type, str(summary)[:80])
        console.print(t)


@app.command()
def approve(review_id: str, note: str = typer.Option(None), by: str = "operator"):
    with SessionLocal() as db:
        review = _resolve_review(db, review_id)
        r = reviews_svc.decide(db, review.id, approve=True, decided_by=by, note=note)
        console.print(f"[green]approved[/green] {r.id} -> request {r.request_id} now done")


@app.command()
def reject(review_id: str, note: str = typer.Option(None), by: str = "operator"):
    with SessionLocal() as db:
        review = _resolve_review(db, review_id)
        r = reviews_svc.decide(db, review.id, approve=False, decided_by=by, note=note)
        console.print(f"[yellow]rejected[/yellow] {r.id}; request returned to in_progress")


@app.command()
def show(request_id: str):
    """Show a request with its agent runs, reviews, and bookings."""
    with SessionLocal() as db:
        r = _resolve_request(db, request_id)
        console.print(Panel.fit(
            f"id: {r.id}\nmember: {r.member_id}\ntype: {r.type}\n"
            f"state: [bold]{r.state}[/bold]\nsummary: {r.summary}",
            title="request",
        ))

        runs = db.query(AgentRun).filter(AgentRun.request_id == r.id).order_by(AgentRun.created_at).all()
        if runs:
            t = Table(title="agent runs")
            for col in ("agent", "model", "outcome", "in", "out", "ms"):
                t.add_column(col)
            for run in runs:
                t.add_row(run.agent_name, run.model, run.outcome,
                          str(run.input_tokens), str(run.output_tokens), str(run.latency_ms))
            console.print(t)

        revs = db.query(Review).filter(Review.request_id == r.id).all()
        if revs:
            t = Table(title="reviews")
            for col in ("id", "action", "status", "decided_by"):
                t.add_column(col)
            for rv in revs:
                t.add_row(rv.id[:8], rv.action_type, rv.status, rv.decided_by or "")
            console.print(t)

        bookings = db.query(Booking).filter(Booking.request_id == r.id).all()
        if bookings:
            t = Table(title="bookings")
            for col in ("id", "description", "status", "ref"):
                t.add_column(col)
            for b in bookings:
                t.add_row(b.id[:8], b.description, b.status, b.confirmation_ref or "")
            console.print(t)


# ---------- helpers: short-id prefix lookup ----------

def _resolve_review(db, id_or_prefix: str) -> Review:
    review = db.get(Review, id_or_prefix)
    if review:
        return review
    matches = db.query(Review).filter(Review.id.like(f"{id_or_prefix}%")).all()
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise typer.BadParameter(f"no review matches {id_or_prefix}")
    raise typer.BadParameter(f"ambiguous prefix {id_or_prefix} ({len(matches)} matches)")


def _resolve_request(db, id_or_prefix: str) -> RequestModel:
    r = db.get(RequestModel, id_or_prefix)
    if r:
        return r
    matches = db.query(RequestModel).filter(RequestModel.id.like(f"{id_or_prefix}%")).all()
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise typer.BadParameter(f"no request matches {id_or_prefix}")
    raise typer.BadParameter(f"ambiguous prefix {id_or_prefix} ({len(matches)} matches)")


def _resolve_member(db, id_or_prefix: str) -> Member:
    m = db.get(Member, id_or_prefix)
    if m:
        return m
    matches = db.query(Member).filter(Member.id.like(f"{id_or_prefix}%")).all()
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise typer.BadParameter(f"no member matches {id_or_prefix}")
    raise typer.BadParameter(f"ambiguous prefix {id_or_prefix}")


if __name__ == "__main__":
    app()
