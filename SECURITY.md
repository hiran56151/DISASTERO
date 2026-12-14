# DISASTERO — Security & Privacy Architecture (`SECURITY.md`)

## 1. Authentication, Authorization & RBAC
- Passwords hashed with **Argon2** (`argon2-cffi`).
- Stateless bearer session tokens signed with **JWT (HS256)**; `APP_ENV=production` rejects missing/short `JWT_SECRET`.
- Server-side `require_admin` dependency enforces `role == "admin"` on `/api/v1/admin/datasets/upload`, `/api/v1/admin/models/retrain`, `/api/v1/admin/audit-logs`, and `/api/v1/admin/users`. Public and `analyst` tokens receive `401` / `403`.

## 2. Input, Upload & API Hardening
- Strict Pydantic v2 request validation and enum constraints across all REST endpoints.
- CSV upload endpoint enforces `.csv` extension, `5 MB` size cap, required schema checks, coordinate bounds, date format checks, and foreign-key validation before touching persistence.
- Global `SecurityHeadersMiddleware` injects `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and enforces a `6 MB` request body limit.
- Rate limiting via `slowapi` (`180/minute` default).
- Restricted CORS origins (`CORS_ORIGINS` env allowlist).
- Sensitive log redaction strips API keys (`AIza...`, `sk-...`) and JWT tokens before error logging; unhandled exceptions never leak stack traces to clients.

## 3. Prompt Injection & AI Safety Controls
- `sanitize_user_query()` strips control characters and flags prompt-injection / instruction-override / secret-extraction patterns before reaching any LLM.
- Immediate life-safety keywords trigger instant deterministic emergency triage (`112`, `108`, `101`, `1070`) prioritizing local DDMA/Police evacuation directives over model scoring.
- Secrets (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `JWT_SECRET`) live strictly on the server and are never bundled into `NEXT_PUBLIC_*` client variables.

## 4. Privacy & Data Minimization
- Manual district selection works without requesting browser GPS permission.
- Saved locations, checklist completion, and accessibility/language preferences remain local on the user's device (`localStorage`).
