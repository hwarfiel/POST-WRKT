# POST-WRKT — Backend

FastAPI + SQLAlchemy 2.x backend for POST-WRKT. Runs locally against SQLite with
no external services; production targets PostgreSQL (PostGIS + pg_trgm) + Redis +
object storage (R2/S3).

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"          # add ".[postgres]" for the psycopg driver
cp .env.example .env
uvicorn app.main:app --reload
```

Interactive API docs: <http://localhost:8000/docs>.

## Project layout

```
app/
  config.py         Env-driven settings (get_settings()).
  database.py       Engine, session factory, Base, init_db().
  security.py       PBKDF2 password hashing + JWT access/refresh tokens.
  deps.py           Auth dependency + RBAC guards (verified/staff/super_admin).
  schemas.py        Pydantic request/response models (the API contract).
  queries.py        Shared visibility checks + PostOut/ProfileOut serialization.
  models/           ORM models: user, post, social, safety.
  services/
    streaks.py      Pure local-day/streak logic (heavily unit-tested).
    storage.py      Object storage (local | s3) + EXIF-strip hook.
    moderation.py   Image scan (stub | rekognition) + CSAM→NCMEC hook.
    email.py        Transactional email (console | provider).
    geo.py          Coarse geohash for Discover (never exact coordinates).
  routers/          auth, posts, feed, profiles, social, discover,
                    notifications, admin.
  main.py           App assembly + health / onboarding-definition endpoints.
tests/              Pytest suite (see below).
alembic/            Migration environment + versions.
```

## Tests

```bash
pytest -q -W ignore::UserWarning
```

Priority coverage (from the spec) lives in:

- `test_streaks.py` — streak calc across timezones & midnight boundaries.
- `test_posts.py` — one-post-per-day, moderation gating, delete-doesn't-free-slot.
- `test_auth.py` — age gate, password policy, verification gating, lockout, refresh.
- `test_privacy_and_social.py` — private-account access, block/report, feed scope.
- `test_admin_and_deletion.py` — RBAC, audit log, account-deletion completeness.

## Migrations

The schema is defined by the ORM models. To generate/apply migrations:

```bash
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

`alembic/env.py` reads `DATABASE_URL` from the environment, so the same commands
work per-environment. Run `alembic upgrade head` as the deploy release step.

## Key design decisions

- **Local timezone is the unit for "day".** Posts store `local_date` (poster's
  local calendar date); one-post-per-day and streaks key off it so both reset at
  the user's local midnight. Logic is pure and unit-tested in `services/streaks.py`.
- **Moderation gating.** A new post is `pending` (visible only to its author),
  scanned synchronously, and only flipped to `approved` (public) on a passing
  scan. Anything else stays non-public; CSAM triggers the NCMEC hook.
- **RBAC, not a spoofable flag.** `User.role` is a first-class enum; admin
  endpoints depend on `require_staff` / `require_super_admin`.
- **Pluggable services.** Storage/moderation/email are chosen by env var so the
  code runs locally and swaps to cloud providers in prod without call-site changes.
