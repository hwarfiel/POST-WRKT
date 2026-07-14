# POST-WRKT — Frontend (Expo / React Native)

The mobile client for POST-WRKT, built with **Expo (SDK 52) + Expo Router** in
**TypeScript**, using **TanStack Query** for server state. It runs on iOS,
Android, and the web (via react-native-web), and talks to the FastAPI backend in
[`../backend`](../backend).

## Setup

```bash
cd frontend
npm install
npm start          # Expo dev server — press i / a / w for iOS / Android / web
```

Point the app at your API by editing `extra.apiBaseUrl` in `app.json`
(defaults to `http://localhost:8000`). Start the backend first (see
[`../backend/README.md`](../backend/README.md)).

### Checks

```bash
npm run typecheck    # tsc --noEmit
npm run lint         # eslint
npm run export:web   # bundles the whole app for web (build smoke test)
```

## Project layout

```
app/                         Expo Router routes (file-based navigation)
  _layout.tsx                Providers: SafeArea, QueryClient, Theme, Auth
  index.tsx                  Redirects to tabs or login based on auth
  (auth)/login | signup      Auth screens (age gate + legal acceptance)
  (tabs)/
    feed                     Today's posts from people you follow (+ onboarding)
    discover                 Typo-tolerant search + nearby (coarse location)
    post                     The daily ritual: in-app camera (NATTY) / upload (NOT-NATTY)
    notifications            In-app notification center
    profile                  Streak, Days Worked Out, settings, delete account
  post/[id]                  Post detail + comments
  user/[username]            Other profiles + follow / block / report
src/
  api/          client.ts (fetch + token refresh), hooks.ts (Query), types.ts
  auth/         AuthContext (login/signup/logout, /me)
  theme/        ThemeContext + color tokens (light/dark, from docs/BRANDING.md)
  components/   ui.tsx primitives, NattyTag, PostCard
  lib/          storage.ts (SecureStore/AsyncStorage), upload.ts (presigned PUT)
assets/         logo.png
```

## How it maps to the spec

- **NATTY / NOT-NATTY** — `NattyTag` renders the green/red badge with icon **and**
  text (never color alone) and a screen-reader label; the Post screen sets the
  source from the capture path (in-app camera vs. library).
- **Auth** — email/password with JWT access+refresh; tokens live in the device
  secure enclave (`expo-secure-store`) on native. Signup enforces the 17+ gate and
  explicit EULA/Terms/Privacy acceptance.
- **Local timezone** — signup sends the device IANA timezone; the backend computes
  the daily window and streaks in local time.
- **Feed vs Discover** — feed is people-you-follow with an onboarding empty state;
  Discover is search + coarse-location nearby.
- **Safety** — block, report, and hide are wired on posts and profiles.
- **Light/dark** — fully themed and user-selectable (Profile → Appearance), WCAG
  AA color tokens, Dynamic Type via default font scaling.

## Notes / scope

- Photo bytes upload via a presigned PUT (`src/lib/upload.ts`). Against the local
  dev backend the presign URL is a placeholder, so the PUT is best-effort and the
  post is still created — the flow is exercisable without cloud storage. In
  production (S3/R2 backend) the bytes land in object storage.
- Push notifications (Expo → APNs/FCM) are represented by the in-app notification
  center; wiring device push tokens is a follow-up.
