# POST-WRKT — Build Specification (v2)

> A daily photo-based fitness social app. "BeReal for fitness."
> This is the build brief for Claude Code. Sections marked **[DECISION]** are defaults I chose to unblock the build — change them if you disagree.

---

## Description

POST-WRKT is a social app built around a single daily ritual: post one photo of your workout.

- **NATTY** — the photo was captured live inside the app (green tag).
- **NOT-NATTY** — the photo was uploaded from the camera roll (red tag).

**[DECISION] Naming note:** In fitness culture "natty" means steroid-free, so this label can read as an accusation. I kept your naming because it's your brand, but the app must show a one-line definition on first launch ("NATTY = shot live in-app, NOT-NATTY = uploaded") so the meaning is unambiguous. Also note the badge is a *proxy* for authenticity, not proof — in-app capture can be spoofed by pointing the camera at a screen. Don't market it as tamper-proof.

---

## Tech Stack

| Layer | Choice |
| --- | --- |
| Backend | **Python + FastAPI** (async, great for image/upload workloads) |
| ORM / migrations | **SQLAlchemy 2.x + Alembic** |
| Database | **PostgreSQL** with extensions: **PostGIS** (geo queries for Discover), **pg_trgm** (typo-tolerant user search) |
| Cache / sessions / rate limiting | **Redis** |
| Object storage | **Cloudflare R2 or AWS S3** (photos live here, NOT in Postgres, NOT on Railway's disk) |
| CDN | **Cloudflare / CloudFront** in front of storage |
| Frontend | **React Native via Expo** (simplifies camera, push, and store builds) |
| Server state (mobile) | **TanStack Query** |
| Auth tokens | **JWT access + refresh**, refresh stored in device secure storage (Keychain / Keystore) |
| Transactional email | **AWS SES / Resend / Postmark** (verification, password reset) |
| Push notifications | **Expo Notifications** → APNs (iOS) + FCM (Android) |
| Image moderation | **AWS Rekognition / Hive / Sightengine** |
| Error tracking | **Sentry** |

---

## Architecture & Infrastructure

- **Photo pipeline:** client compresses/resizes before upload (target ~1080px, ~300–500 KB) → uploads via a pre-signed URL directly to object storage → backend stores only the object key + metadata in Postgres → moderation scan runs → photo becomes visible. Strip EXIF/GPS metadata from every image on upload.
- **Two image sizes:** store a full-size and a thumbnail; feed uses thumbnails to cut bandwidth.
- **Environments:** separate `dev`, `staging`, `prod` with isolated databases and buckets. All secrets in environment variables — nothing hardcoded.
- **Timezones — [DECISION] the whole app operates on the user's local device timezone.** "One post per day," the today-feed, and streaks all reset at **local midnight**. Store timestamps in UTC, store each user's timezone, compute "day" in their local zone.
- **Backups:** automated daily Postgres backups; object storage versioning on.

---

## Branding & Design

- Create a branding guide matching the app's fitness theme (energetic, gym-forward palette; green = NATTY, red = NOT-NATTY as accent semantics).
- Use the logo in the `static` folder as the app logo.

## Styling

- Modern and sleek; model interaction patterns on Instagram with a fitness-forward color scheme.
- **Light and dark mode**, both fully supported and user-selectable.
- **Accessibility:** support screen readers, dynamic type sizes, and WCAG AA contrast in both themes.
- Use the front-end design skill when building the UI.

---

## Features

### Authentication

- Create account with email + password; sign in with email + password.
- **Email verification required** before first post.
- Password reset via email.
- **Age gate at signup** — collect date of birth. **[DECISION] Minimum age 17+** (body-photo + social features). Block under-minimum accounts.
- **[DECISION]** Password rules (min length, complexity), **rate limiting + temporary lockout** on repeated failed logins, and rate limiting on password-reset requests.
- EULA + Privacy Policy + Terms acceptance captured at signup (see Legal).
- *Note:* if you later add Google/social login, Apple then **requires** Sign in with Apple too. Email-only today means it's not required yet.

### Feed

- **[DECISION] Feed scope = people the user follows.** Shows today's posts from followed accounts, newest → oldest. (Global/nearby discovery lives in Discover — keep them separate so the feed scales.)
- Each post shows the **NATTY (green) / NOT-NATTY (red)** tag.
- **Muscle** reaction (the "like" — a flexed-arm icon) on each post.
- **[DECISION] Comments included** on posts (BeReal has them; core to engagement).
- **Hide post** — remove a single post from your feed.
- **Block user** — a distinct, required action (blocking hides all their content and prevents interaction). *Apple rejects UGC apps without user blocking.*
- **Report** — on every post and every profile, for inappropriate content.
- **Empty state / onboarding:** a brand-new user follows nobody, so on first run suggest accounts to follow and surface Discover, or the feed looks broken.

### Post

- One post per day, enforced per user in their local timezone.
- Photo captured in-app → **NATTY**; uploaded from library → **NOT-NATTY**.
- In-app camera supports **front and rear** cameras.
- **Optional caption** on each post.
- **Moderation:** every photo is scanned before it goes public (see Content Moderation). Define the in-between state (I recommend: show to the poster immediately, make public only after the scan passes).
- Rules for editing/deleting a post and whether deleting frees up the daily slot — **[DECISION]** caption editable; deleting a post does NOT grant a second post that day (prevents gaming).

### Profile

- **Public** (anyone can view + follow) or **Private** (follow requests must be approved).
- Profile photo, changeable anytime; display name + unique username; short bio.
- Total posts shown as **"Days Worked Out."**
- **Streak** = consecutive days posted; misses a local-midnight day → resets to 0. Define the exact rule explicitly and unit-test it (this is the easiest thing to get wrong and the fastest way to anger users).
- Optional public **workout schedule** section.
- **Block** available from the profile.
- **Delete account** — double confirmation, explicit "this is permanent and cannot be undone" messaging, and actual data deletion per the compliance section.

### Discover

- Today's posts from **public** profiles near the user (with NATTY / NOT-NATTY tags).
- **User search** with typo tolerance (Postgres `pg_trgm` similarity, or a search service like Typesense/Algolia).
- **Suggested friends** from nearby public users.
- **Location safety — [DECISION]** never expose exact coordinates. Fuzz location to city/area level only; "nearby" uses coarse geohashing. Location access is opt-in with clear consent.

### Notifications (new — was missing)

- Push via Expo Notifications (APNs + FCM) for: someone muscled your post, new follower, follow request, follow request accepted, comment on your post.
- **[DECISION]** Optional daily "time to post" reminder.
- In-app notification center mirroring pushes; per-type notification settings.

---

## Legal & Compliance (new — required for both app stores)

- **Privacy Policy + Terms of Service** — mandatory to submit to either store.
- **EULA prohibiting objectionable content and abusive behavior**, accepted at signup — required by Apple Guideline 1.2 for UGC apps.
- **Report + Block + published contact method**, and a commitment to act on reports (target within 24h) — the Apple 1.2 UGC checklist.
- **Age-restriction mechanism** (Guideline 1.2.1) consistent with the 17+ gate.
- **GDPR / CCPA:** support data export and full account deletion; consent for location and notifications.
- **CSAM detection + NCMEC reporting** — legally mandatory in the US for any app accepting user photos. The moderation provider must flag it and there must be a reporting pathway. Do not skip this.
- **App Store data labels:** complete Apple's Privacy Nutrition Labels and Google's Data Safety form.

## Content Moderation (expanded)

- Automated scan on every uploaded image via **[DECISION] AWS Rekognition** (or Hive/Sightengine) — detect nudity/sexual content, violence/gore, and CSAM. (Rekognition: use the synchronous `DetectModerationLabels` per-image call for real-time scanning.)
- **Moderation queue** in the developer dashboard for human review of flagged/reported content.
- **Appeals path** for wrongly-flagged posts.
- Decide and document the publish timing (recommended: public only after auto-scan passes).

---

## Developer / Admin

- **Role-based access control (RBAC)**, not a spoofable "user type" flag. **[DECISION]** two roles: `moderator` and `super_admin`.
- Admins can view any profile (public or private) and delete any post.
- **Moderation dashboard:** review reported + auto-flagged photos, delete them, and resolve reports.
- **Ban accounts** from the platform.
- **Audit log** of every admin action (who deleted/banned what, when) — for accountability and dispute resolution.
- **Analytics dashboard:** DAU / MAU, new signups, retention (D1/D7/D30), posts per day, NATTY vs NOT-NATTY ratio, report volume + resolution time, active bans, streak distribution, follow-graph growth.

---

## Testing

- Unit + integration test suite that runs on every deploy so each release is verified.
- **Priority coverage:** streak calculation across timezones and midnight boundaries, one-post-per-day enforcement, auth + token refresh, moderation gating (a flagged image must never go public), private-account access control, block/report behavior, and account-deletion completeness.
- API contract tests; basic mobile UI smoke tests.
- CI runs the suite on every push; block deploys on failure.

---

## Deployment & README

Create a README covering:

- **Railway:** backend + Postgres + Redis, environment variables, running Alembic migrations, connecting object storage and CDN. (Reminder: Railway disk is ephemeral — photos must live in R2/S3, never on the Railway filesystem.)
- **Apple App Store:** Apple Developer Program ($99/yr), Expo EAS build + submit, App Privacy labels, age rating questionnaire, and a **working demo reviewer account** (reviewers need real credentials to approve a login-gated app).
- **Google Play:** Play Console ($25 one-time), Data Safety form, AAB build via EAS.
- Environment/secrets setup, and a staging → prod promotion flow.

## Code Quality

- Document all code so a non-author can follow what each module does and what it interacts with.
- Consistent linting/formatting (ruff/black for Python; ESLint/Prettier for RN).

---

## Summary of [DECISION] defaults (override any of these)

1. Kept NATTY / NOT-NATTY naming, added an in-app definition and "not tamper-proof" framing.
2. Stack: FastAPI + Postgres (PostGIS + pg_trgm) + Redis + Expo.
3. Object storage + CDN mandatory; photos never on Railway disk.
4. All time logic on the user's **local** timezone; streaks reset at local midnight.
5. Feed = people you follow; Discover = nearby public.
6. Comments included; captions included.
7. Minimum age 17+.
8. Location fuzzed to city level.
9. Deleting a post does not grant a second daily post.
10. Two admin roles (moderator, super_admin) with a full audit log.
