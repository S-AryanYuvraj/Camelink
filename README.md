# Camelink

Camelink is a URL shortener built around campaign attribution: one
destination URL gets a separate short link per channel (Instagram, email,
QR flyer, and so on), so click analytics show which channel actually
drove traffic instead of one blended count.

## Features

- **Campaigns and channel links:** one campaign, many channel-tagged
  short links with optional custom codes.
- **Cached redirects:** cache-aside lookup in Redis with a database
  fallback on a miss; deactivating a link or campaign invalidates the
  cached entry. If Redis is unreachable the backend falls back to an
  in-memory cache (local development only).
- **Click telemetry:** device, browser, OS, referrer, and a hashed
  visitor IP are recorded in a background task after the redirect
  response, so logging does not block the visitor.
- **Analytics:** total and unique clicks, per-channel share, daily
  timeline, device/browser/OS/referrer breakdowns, and CSV export of
  click logs (authenticated).
- **QR codes:** generated in the dashboard for each channel link (PNG
  download).
- **Auth:** JWT bearer tokens with bcrypt password hashing; every
  campaign, link, and analytics query is scoped to its owner.

## Architecture

```mermaid
flowchart LR
    Visitor -->|GET /{code}| API[FastAPI backend]
    API -->|cache-aside lookup| Redis[(Redis)]
    API -->|cache miss| DB[(PostgreSQL)]
    API -->|302 redirect| Visitor
    API -.->|background task| Telemetry[Click telemetry]
    Telemetry --> DB
    Dashboard[React dashboard] -->|JWT API calls| API
```

- The redirect path checks Redis first and only queries PostgreSQL on a
  cache miss, then populates the cache for the next request.
- Telemetry runs after the response as a FastAPI background task.
- The dashboard talks to the same API with a bearer token; the CSV
  export is fetched with that token, not opened as a bare link.

## Tech stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, Recharts |
| Backend | Python, FastAPI, SQLAlchemy 2 (async), Pydantic v2, PyJWT, bcrypt |
| Data | PostgreSQL 16, Redis 7 (SQLite for local development) |
| Tooling | Docker Compose, GitHub Actions CI (backend tests + frontend build) |

## Quickstart

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then set a real SECRET_KEY in .env
uvicorn app.main:app --reload --port 8000
```

`SECRET_KEY` is required; there is no default, so the app will not start
with a known signing key. With no `DATABASE_URL` set, local development
uses SQLite. API docs are at `http://localhost:8000/docs` and the health
check at `http://localhost:8000/health`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### Docker Compose (PostgreSQL, Redis, backend)

```bash
cp .env.example .env            # set POSTGRES_PASSWORD and SECRET_KEY
docker compose up --build -d
```

Secrets come from `.env`, which is gitignored; nothing secret is
committed. Compose does not include the frontend service yet, so run the
frontend separately with `npm run dev`.

## Tests

```bash
cd backend
pytest
```

6 tests cover the full campaign/link/redirect/analytics/CSV flow plus
auth enforcement, unknown-code 404s, cache population and invalidation
on deactivation, inactive-campaign blocking, and channel ordering by
clicks.

## Measured locally

Local development machine, SQLite + local Redis, warm cache, redirect
latency measured without following the redirect:

- 200 sequential redirects: p50 2.1 ms, p95 4.6 ms.
- 500 redirects at concurrency 20: 498 requests/second, p50 35 ms,
  p95 39 ms; all 520 clicks (including warmup) were persisted.

These are local numbers on a shared machine, not production benchmarks.

## Limitations

- Click telemetry is best-effort: it retries transient write contention,
  but it is not a durable queue, so a process crash can lose clicks that
  have not been written yet. A queue (for example Redis Streams or a
  task worker) is the natural next step.
- The in-memory cache fallback is per-process and only suitable for
  local development; run Redis anywhere real.
- No rate limiting on the public redirect route yet.
- Tables are created on startup; there are no managed migrations yet.
