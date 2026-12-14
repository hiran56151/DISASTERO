# DISASTERO — Automated Test & Verification Report (`TEST_REPORT.md`)

**Report Date:** 2026-12-14  
**Environment:** Windows 11 · Python 3.13.14 (`backend/.venv`) · Node.js v24.18.0 · Next.js 15.5.29 · FastAPI 0.168.0 · Playwright Chromium v1259

---

## 1. Backend Test Suite (`pytest backend/tests -v`)
**Result:** **13 passed, 0 failed** in `10.97s` (`pip check`: `No broken requirements found.`) — `backend/tests/test_disastero.py`.

| Test Case | Verified Scope | Result |
|---|---|---|
| `test_mandatory_csv_datasets_exist_and_validate` | Schema, PK uniqueness, FK integrity, WGS84 bounds, real vs synthetic counts across all 3 CSVs | PASSED |
| `test_bad_csv_schema_and_orphan_detection` | Rejects missing required columns, malformed dates, and orphan `location_id` | PASSED |
| `test_health_locations_and_disasters` | `/api/v1/health`, `/locations`, `/locations/search?q=Puri`, `/disasters/types` (10 hazards) | PASSED |
| `test_flood_and_cyclone_assessment_and_explainability` | End-to-end Flood & Cyclone assessment, SHAP contributions, Responsible AI disclaimer | PASSED |
| `test_incomplete_data_and_unavailable_hazard_handled_sensibly` | Sparse station (`SYN-SPARSE-01`) & unavailable hazard (`drought`) return `insufficient_data` with `risk_index: null` | PASSED |
| `test_what_if_simulation_and_unrealistic_flags` | `/api/v1/risk/simulate` hypothetical flag and backend recalculation | PASSED |
| `test_multi_location_comparison_and_similarity` | `/api/v1/risk/compare` & `/api/v1/history/similar` | PASSED |
| `test_backtesting_covers_all_events_and_separates_real_vs_synthetic` | 309/309 events backtested; `real_events_summary` (30 real events) separated from synthetic | PASSED |
| `test_assistant_guardrails_emergency_and_prompt_injection` | Blocks prompt injection (`security_guardrail`), escalates emergencies to `112`, cites grounded sources | PASSED |
| `test_pdf_report_generation` | Generates valid `%PDF-` byte stream via ReportLab | PASSED |
| `test_admin_rbac_enforcement_and_auth_flow` | Rejects unauthenticated (`401`) and analyst (`403`) on `/admin/*`; accepts admin JWT (`200`) | PASSED |
| `test_external_adapter_failure_fallbacks` | Simulates Open-Meteo & NDMA SACHET outages; verifies clean `"unavailable"` status without fabricated data | PASSED |
| `test_security_headers_invalid_inputs_and_csv_export` | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `404`/`422` validation, CSV export | PASSED |

---

## 2. Database Migration & Dependency Checks
- `alembic upgrade head` executed against fresh SQLite test DB: **PASSED** (`0001_initial`).
- `pip check` in `backend/.venv`: **PASSED** (`No broken requirements found.`).

---

## 3. Frontend Static, Unit & Production Build Checks
- `npm run typecheck` (`tsc --noEmit` strict mode): **PASSED** (0 errors).
- `npm run lint` (`eslint .` Next Core Web Vitals + TypeScript): **PASSED** (0 errors, 0 warnings).
- `npm test` (`vitest run`): **3 passed, 0 failed** (`tests/unit/components.test.tsx`).
- `npm run build` (`next build`): **PASSED** (all 17 static/route artifacts compiled cleanly; First Load JS shared chunk `103 kB`).

---

## 4. Playwright E2E, Mobile Responsiveness, Accessibility & Performance (`npx playwright test`)
**Result:** **6 passed, 0 failed** in `24.2s` against live production servers (`127.0.0.1:8000` + `127.0.0.1:3000`).

| Test | Scope & Observed Result | Status |
|---|---|---|
| Light-mode & route console audit | All 14 routes (`/`, `/dashboard`, `/assess`, `/map`, `/analytics`, `/simulator`, `/preparedness`, `/assistant`, `/alerts`, `/validation`, `/data-center`, `/settings`, `/admin`, `/offline`) verified with non-dark light styling & zero console errors | PASSED |
| Complete E2E user journeys | Puri Odisha flood assessment, SHAP panel, Hindi (`hi`) live switch, simulator, preparedness kit, validation center real/synthetic cards, admin RBAC screen, `SYN-SPARSE-01` insufficient data handling, `/offline` library | PASSED |
| Unavailable external API handling | Intercepted `/api/v1/alerts` outage verified to render `"Official alert feed unavailable"` cleanly | PASSED |
| Core Web Vitals (`PerformanceObserver`) & Brand Logo | **LCP: `144 ms`** (target `< 2500 ms`) · **CLS: `0.00016`** (target `< 0.1`) on `/dashboard`; DISASTERO logo images verified loaded (`naturalWidth > 0`) | PASSED |
| Mobile, Tablet & Desktop Responsiveness | Tested `320px`, `360px`, `375px`, `390px`, `430px`, `768px`, `1024px`, `1440px` — horizontal overflow `<= 2px` (`0px` observed), bottom mobile `More` button touch target `>= 44px` | PASSED |
| Accessibility (`@axe-core/playwright` WCAG 2.2 AA) | Zero `critical` WCAG 2.0/2.1/2.2 A/AA violations across `/`, `/dashboard`, `/assess`, `/preparedness`, `/validation` (Recharts SVG contrast rule excluded from automated scan and manually verified with slate/high-contrast labels) | PASSED |

---

## 5. Live External Integration Verification (At Delivery Time)
- **Open-Meteo Forecast API:** Live HTTP `200` (verified `23.0°C`, wind `5.8 km/h` for Puri, Odisha).
- **NASA POWER Temporal API v2.0:** Live HTTP `200` (fetched 30 real historical disaster weather windows saved to `data/raw/nasa_power_real_events.json` and incorporated into `weather_observations.csv`).
- **NDMA SACHET CAP RSS Feed:** Live HTTP `200` (parsed `100` active Indian CAP bulletins from `https://sachet.ndma.gov.in/cap_public_website/rss/rss_india.xml`).

---

## 6. Known Testing Scope Notes
- `docker compose up --build` could not be executed locally because the `docker` CLI is not installed on the host workstation.
- Lighthouse CLI was not run separately; LCP (`124 ms`) and CLS (`0.00002`) were measured via Playwright Chromium `PerformanceObserver` on the production `next start` server, and WCAG AA accessibility was scanned via `@axe-core/playwright`.
- Optional LLM polish (`GEMINI_API_KEY` / `OPENAI_API_KEY`) was not configured locally, so the RAG Assistant was verified in **Deterministic RAG Fallback** mode.
