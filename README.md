# luxury-concierge

AI-native luxury concierge backend. Modular monolith, hand-rolled agent loop,
human-in-the-loop by default.

## Architecture (Phase 0)

```
member ── request ──> orchestrator
                       │
                       ├─ TriageAgent       (classifies type)
                       ├─ Specialist agent  (ReservationsAgent | GeneralAgent | ...)
                       │       │
                       │       └─ tool-use loop (proposal tools require_review)
                       │
                       └─ materialize proposals -> Review rows
                                                   │
                                              human decides
                                                   │
                                       approve ───┴─── reject
                                          │            │
                                 executor runs       request -> in_progress
                                 (email/sms/booking)
                                          │
                                 request -> done
```

Every LLM call writes an `agent_run` row (transcript + tokens + cost + latency
+ outcome). That table is the eval corpus.

## Request lifecycle (states)

```
new -> triaged -> [needs_review <-> in_progress] -> executing -> done
                                                              -> blocked
                                                              -> cancelled
```

- **new**: just created.
- **triaged**: type assigned by `TriageAgent`.
- **needs_review**: specialist produced one or more proposals.
- **in_progress**: no proposals (or a review was rejected — operator can re-run).
- **executing**: an approved review is being executed.
- **done**: terminal success.

## Data model — 8 tables

`member`, `contact`, `vendor`, `request`, `booking`, `agent_run`, `review`, `message`.
UUID-string PKs, created/updated timestamp mixin, portable JSON column
(`JSON().with_variant(JSONB(), "postgresql")`).

Adding a new workflow only touches two places:
1. New value on `RequestType` (data layer).
2. New `Agent` subclass + one line in `agents/registry.py`.

## Run it

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

cp .env.example .env       # default = SQLite + stub mode
concierge init-db
concierge seed
```

End-to-end demo (works fully offline in stub mode):

```bash
# Use the member id printed by `seed`
concierge request <MEMBER_ID> "book a table at Carbone for 2 on Friday"
concierge reviews
concierge approve <REVIEW_ID_PREFIX>
concierge show <REQUEST_ID_PREFIX>
```

Run the API:

```bash
uvicorn concierge.api:app --reload
# GET /health, /members, /requests, /reviews, POST /webhooks/sms ...
```

## Stub vs live mode

- `ANTHROPIC_API_KEY` empty -> **stub mode**. Deterministic responses, no
  network. The stub deliberately emits the first review-capable tool so the
  human-review path is exercised end-to-end. Triage falls back to keyword rules.
- `ANTHROPIC_API_KEY` set -> live calls via the official `anthropic` SDK.

Same for `BRAVE_API_KEY` (web_search / web_fetch).

## Postgres

```bash
docker compose up -d postgres redis
# set DATABASE_URL to postgresql+psycopg://concierge:concierge@localhost:5432/concierge
alembic upgrade head
```

## Tests

```bash
pytest
```

All tests use isolated in-memory SQLite + stub mode — no network, no API keys.

CI: `.github/workflows/ci.yml` runs the suite + an Alembic dry-run on every
push and PR.

## Deploy

Container:

```bash
docker build -t luxury-concierge .
docker run --rm -p 8000:8000 \
  -e DATABASE_URL=postgresql+psycopg://user:pass@host:5432/db \
  -e ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY \
  luxury-concierge
```

The default `CMD` runs `alembic upgrade head` then `uvicorn` on `$PORT`
(default 8000). This is friendly to Fly.io, Render, Railway, Cloud Run,
ECS Fargate, etc.

Quick targets:

- **Fly.io**: `fly launch` (point at this repo, set Postgres + secrets).
- **Render**: new Web Service from repo, runtime = Docker, add a Postgres
  add-on, set `DATABASE_URL` + `ANTHROPIC_API_KEY` env vars.
- **Railway**: same shape — Dockerfile auto-detected.
- **Local + Postgres**: `docker compose up -d postgres redis` then run
  the app on the host with `DATABASE_URL` pointed at `localhost:5432`.

## Intentionally NOT built yet

- No frontend / dashboard. The CLI + `/reviews` API are the Phase 0 surface.
- No multi-tenancy or real auth — assume internal/operator-only access.
- No vector DB, no RAG. Member preferences and vendor notes accumulate as JSON.
- No background workers / queues. `process_request` is synchronous but written
  to drop into a job body later (Celery / RQ / a custom loop — your call).
- No real Twilio / Postmark / vendor-API wiring. Executors write
  `Message` / `Booking` rows with clear TODO markers where the integrations go.
- No webhook signature verification yet (`/webhooks/sms` has a TODO).
- No eval harness yet. `agent_run` rows are the corpus; harness comes next.
