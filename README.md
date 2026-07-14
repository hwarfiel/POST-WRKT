# POST-WRKT

> A daily photo-based fitness social app — "BeReal for fitness."
> Post one photo of your workout each day. **NATTY** (green) = shot live in-app;
> **NOT-NATTY** (red) = uploaded from your camera roll.

> ⚠️ The NATTY badge is a *proxy* for authenticity, not proof — in-app capture can
> be spoofed by pointing the camera at a screen. It is **not** marketed as
> tamper-proof, and the app shows a one-line definition on first launch.

---

## What's in this repository

| Path | What it is |
| --- | --- |
| `backend/` | **FastAPI** backend — the implemented, tested core of the product. |
| `frontend/` | **Expo / React Native** (TypeScript) mobile client — iOS, Android, and web. |
| `docs/BRANDING.md` | Brand & design guide (palette, NATTY/NOT-NATTY semantics, theming). |
| `docs/legal/` | Privacy Policy, Terms of Service, and EULA templates (App Store required). |
| `static/` | App logos (`logo.png`, `logo2.png`). |
| `creationPrompt.md` | The original build brief. |
| `.github/workflows/ci.yml` | CI: runs ruff + pytest on every push/PR. |

### Implementation status (read this first)

The **backend is real, runnable, and tested** (41 passing tests, lint-clean). It
implements: email/password auth with JWT access+refresh, email verification &
password reset, the age gate and login lockout, one-post-per-day enforcement in
the user's local timezone, streak logic, the follow feed, Discover (coarse
geohash + typo-tolerant search), Muscle reactions, comments, hide/block/report,
private-account access control, moderation gating (a flagged image never goes
public) with a CSAM→NCMEC hook, notifications, permanent account deletion, and a
full RBAC admin/moderation surface with an audit log and analytics.

To keep the project installable and testable with **zero external accounts**, the
following are behind pluggable service interfaces with working local/stub
implementations (swap the backend via env vars for production):

- **Object storage** (`app/services/storage.py`) — `local` for dev; `s3` for R2/AWS.
- **Image moderation** (`app/services/moderation.py`) — `stub` for dev; `rekognition` for prod.
- **Email** (`app/services/email.py`) — `console` for dev; SES/Resend/Postmark for prod.

The **Expo / React Native mobile client** (`frontend/`) is built in TypeScript
with Expo Router and TanStack Query: auth (age gate + legal acceptance), the
NATTY/NOT-NATTY posting flow (in-app camera vs. library), feed with onboarding,
Discover (search + coarse-location nearby), profiles with streaks, notifications,
block/report/hide, light/dark theming, and the permanent account-deletion flow.
It type-checks, lints, and bundles for web; see [`frontend/README.md`](frontend/README.md).

**Deferred:** live third-party integrations (real S3/Rekognition/SES accounts)
and device push-token wiring for Expo Notifications.

---

## Quick start (backend)

```bash
cd backend
python -m venv .venv
# Windows:  .venv\Scripts\activate     |  macOS/Linux:  source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env            # defaults run against a local SQLite file
uvicorn app.main:app --reload   # API at http://localhost:8000, docs at /docs
```

Run the checks:

```bash
ruff check app tests
pytest -q -W ignore::UserWarning
```

See [`backend/README.md`](backend/README.md) for the full developer guide.

---

## Deployment

### Railway (backend + Postgres + Redis)

1. **Provision services:** a Railway project with the API service, a **PostgreSQL**
   plugin, and a **Redis** plugin. On Postgres, enable the `postgis` and `pg_trgm`
   extensions (`CREATE EXTENSION ...`).
2. **Object storage is mandatory and separate.** Railway's disk is **ephemeral** —
   photos must live in **Cloudflare R2 or AWS S3**, never on the Railway
   filesystem. Put a CDN (Cloudflare/CloudFront) in front and set `CDN_BASE_URL`.
3. **Environment variables** (set in Railway, never commit): `SECRET_KEY`,
   `DATABASE_URL`, `REDIS_URL`, `STORAGE_BACKEND=s3` + your R2/S3 credentials,
   `MODERATION_BACKEND=rekognition` + AWS creds, `EMAIL_BACKEND` + provider creds,
   `CDN_BASE_URL`, `ENV=prod`. Full list in [`backend/.env.example`](backend/.env.example).
4. **Migrations on release:** run `alembic upgrade head` as the release command so
   each deploy applies pending migrations before the new code serves traffic.
5. **Backups:** enable automated daily Postgres backups and object-storage
   versioning.

### Environments & promotion flow

Keep isolated `dev`, `staging`, and `prod` — **separate databases and storage
buckets**, distinct secrets per environment. Promote **staging → prod** only after
CI is green on `main` and a smoke test passes against staging. CI (`.github/
workflows/ci.yml`) blocks merges when lint or tests fail.

### Apple App Store (via Expo EAS)

- **Apple Developer Program** — $99/yr.
- Build & submit with **EAS** (`eas build` / `eas submit`).
- Complete **App Privacy "nutrition labels"** and the **age-rating questionnaire**
  (consistent with the 17+ gate).
- Provide a **working demo reviewer account** — reviewers need real credentials to
  approve a login-gated app.
- Apple **Guideline 1.2 (UGC)** requires: the EULA, in-app **block** + **report**,
  and a published contact method with a commitment to act on reports within 24h —
  all present in this design.

### Google Play (via Expo EAS)

- **Play Console** — $25 one-time.
- Build an **AAB** with EAS and complete the **Data Safety** form.

---

## Security & compliance highlights

- All secrets are environment variables — nothing hardcoded.
- Passwords stored as PBKDF2-HMAC-SHA256 hashes; JWT access + refresh tokens.
- EXIF/GPS metadata stripped from every uploaded image; exact coordinates are
  never stored (location fuzzed to a city-level geohash).
- Moderation gate ensures a flagged image is never publicly visible; a
  **CSAM → NCMEC** reporting pathway hook exists and must be wired before launch.
- GDPR/CCPA: account deletion actually removes user content and personal data.
- RBAC (`moderator`, `super_admin`) with a full admin **audit log**.
