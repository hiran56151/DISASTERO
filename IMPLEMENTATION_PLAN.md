# DISASTERO — Implementation Plan

## 1. Existing Workspace Assessment
- Initial inspection of `c:\Users\91797\Downloads\DISASTERO` confirmed an empty project directory.
- Installed toolchain verified: Python 3.13.14, Node.js v24.18.0, npm 11.16.0, Git 2.55.0. Docker CLI is not installed on the local host (Dockerfiles and `docker-compose.yml` are still authored cleanly for containerized deployment).
- Architecture selected: **Modular Monolith** (Next.js App Router TypeScript frontend + FastAPI Python backend + SQLite dev / PostgreSQL-PostGIS prod database + scikit-learn/XGBoost/SHAP ML engine).

## 2. Design Direction
- **Human-Centered Light Mode UI**: Clean warm-neutral off-white paper canvas (`#F8FAFC` / `#F7F6F2`), high-contrast slate ink (`#0F172A`), calm civic ocean blue (`#0369A1`), muted coastal teal (`#0F766E`), tactile 1px hairline borders (`#E2E8F0`), zero neon glows or dark cyberpunk gradients.
- **Accessible Risk Semantics**: Color + explicit label + icon pairing (Green Low, Amber Moderate, Orange High, Crimson Critical, Slate Unknown/Insufficient Data).
- **Mobile-First**: Tested across 320px, 360px, 375px, 390px, 430px, 768px, 1024px, and 1440px+ viewports with bottom navigation bar (`Home`, `Map`, `Assess`, `Alerts`, `More`) + accessible mobile drawer + desktop collapsible sidebar.

## 3. Execution Phases
1. **Phase 1 — Foundation**: Directory scaffolding, Python virtualenv, Next.js + Tailwind + shadcn-style primitives, SQLAlchemy schema + Alembic migrations, auth/RBAC, rate limiting, security headers.
2. **Phase 2 — Data & AI Pipeline**: Curate verified Indian historical disaster events (`is_synthetic=false`), construct seeded reproducible synthetic daily/event observations (`is_synthetic=true`, seed=42), validate schemas/missingness/outliers, compute EDA summary, train Logistic Regression / Random Forest / Gradient Boosting / XGBoost per hazard (Flood, Cyclone, plus experimental Extreme Rainfall, Heatwave, Landslide) using chronological splits, compute SHAP explainability, execute rolling-origin historical backtesting across all applicable events.
3. **Phase 3 — Core Application & Pages**: Implement all 13 pages (Landing, Dashboard, Risk Assessment, Interactive Map, Historical Analytics, What-If Simulator, Preparedness Planner, AI Preparedness Assistant, Official Alerts Center, Model Validation Center, Data Transparency Center, Settings & Profile, Admin Dashboard) connected to live FastAPI endpoints.
4. **Phase 4 — External Integrations & Differentiators**: Open-Meteo Forecast/Flood adapter, NASA POWER historical weather adapter, NDMA SACHET CAP RSS alert parser, optional Gemini/OpenAI LLM adapter with deterministic RAG fallback, historical similarity search, multi-location comparison, environmental anomaly detection, ReportLab PDF report generation.
5. **Phase 5 — Mobile, PWA, i18n & Accessibility**: Web App Manifest, service worker + offline preparedness cache + `/offline` page, i18n (`en`, `hi`, `or`, `te`) without losing state, WCAG 2.2 AA semantics, keyboard navigation, reduced motion, card alternatives for wide tables.
6. **Phase 6 — Verification & Hardening**: Pytest unit/integration/security/backtest suite, Vitest component tests, Playwright E2E + mobile viewport + axe accessibility audits, production `next build`, complete documentation (`README.md`, `ARCHITECTURE.md`, `DATA_DICTIONARY.md`, `MODEL_CARD.md`, `SECURITY.md`, `TEST_REPORT.md`, `DEPLOYMENT.md`, `DEMO_SCRIPT.md`).

## 4. Acceptance Criteria Summary
- Every risk index originates from backend ML + transparent scoring + uncertainty calculations.
- Synthetic vs. verified real data is visibly badged across datasets, APIs, backtests, and UI.
- Missing optional credentials (`GEMINI_API_KEY`, `MAPTILER_API_KEY`, `REDIS_URL`) never crash the app.
- Unavailable external feeds explicitly report `"Official alert feed unavailable"` / fallback status rather than fabricating data.
- Every historical event in the dataset is evaluated in the automated backtesting pipeline with real vs. synthetic metrics separated.
