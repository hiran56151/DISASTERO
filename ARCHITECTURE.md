# DISASTERO — System Architecture

## 1. High-Level Architectural Style
DISASTERO is built as a **Modular Monolith** separating presentation, domain APIs, ML inference/explainability, data provenance/validation, and external provider adapters:

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Next.js App Router (TypeScript Strict, Tailwind Light-First UI, PWA)   │
│  ├─ App Shell (Desktop Collapsible Sidebar + Mobile Bottom Nav/Drawer) │
│  ├─ 13 Pages (Landing, Dashboard, Assess, Map, Analytics, Simulator,   │
│  │    Preparedness, Assistant, Alerts, Validation, Data Center,        │
│  │    Settings, Admin)                                                 │
│  ├─ Client State: TanStack Query, Theme Provider, i18n (en/hi/or/te)   │
│  └─ Offline Layer: Service Worker + Cached Guidance & Metadata         │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ REST JSON / PDF Stream (/api/v1/*)
┌───────────────────────────────▼─────────────────────────────────────────┐
│ FastAPI Modular Monolith (Python 3.13, Pydantic v2, SQLAlchemy)         │
│  ├─ Security & Guardrails: Argon2/JWT RBAC, Rate Limiter, Security     │
│  │    Headers, CSV Validator, Prompt-Injection Sanitizer               │
│  ├─ Domain Services:                                                   │
│  │    ├─ RiskEngine (Hazard-specific weights + ML signal + Exposure)   │
│  │    ├─ HistoricalEngine (Frequency, trends, seasonality, evidence)   │
│  │    ├─ UncertaintyEngine (Missingness, freshness, OOD, coverage)     │
│  │    ├─ AnomalyDetector (Rolling z-score & seasonal baseline checks)  │
│  │    ├─ SimilaritySearch (Normalized multi-feature cosine distance)   │
│  │    ├─ PreparednessService (NDMA-grounded household/institution plans)│
│  │    ├─ RagAssistantService (Grounded retrieval + emergency triage)   │
│  │    └─ ReportService (ReportLab structured PDF report generator)     │
│  ├─ ML Inference & Explainability:                                     │
│  │    ├─ Joblib Hazard Pipelines (Flood, Cyclone, Experimental)        │
│  │    └─ SHAP TreeExplainer / LinearExplainer per-prediction drivers   │
│  └─ External Provider Adapters (Resilient Fallbacks):                  │
│       ├─ OpenMeteoAdapter (Forecast + GloFAS Flood API, CC BY 4.0)     │
│       ├─ NasaPowerAdapter (Historical meteorological API)              │
│       ├─ NdmaSachetAdapter (Official CAP 1.2 RSS alerts)               │
│       └─ LlmAdapter (Optional Gemini / OpenAI, deterministic fallback) │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │
┌───────────────────────────────▼─────────────────────────────────────────┐
│ Persistence & Data Artifacts                                            │
│  ├─ SQLite (dev fallback) / PostgreSQL + PostGIS (production)          │
│  ├─ Optional Redis Cache / In-Memory TTL Cache Fallback                │
│  ├─ Mandatory CSV Datasets (data/locations, historical_events, weather)│
│  └─ Serialized ML Models & Backtest Reports (ml/artifacts, evaluation) │
└─────────────────────────────────────────────────────────────────────────┘
```

## 2. Key Architectural Safeguards
1. **Strict Data Provenance**: Every location, event, observation, and backtest evaluation carries `is_synthetic` and `source` provenance. Real-world evaluations and synthetic evaluations are never conflated.
2. **Zero Target Leakage**: Prospective ML training and rolling-origin backtesting exclude post-event impact fields (`severity_score`, `affected_population`, `damage_estimate`, `duration_days`).
3. **Graceful External Degradation**: External API calls use strict timeouts, bounded retries, TTL caching, and explicit `unavailable` statuses without failing core historical/ML workflows.
4. **Separation of Evidence Types**: Historical Risk Index (0–100), Current Observations, Live Forecasts, Official Alerts (NDMA SACHET), and Hypothetical Scenarios are typed separately across API schemas and UI badges.
