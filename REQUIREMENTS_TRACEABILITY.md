# DISASTERO — Requirements Traceability Matrix

| Req ID | Requirement | Module / File Mapping | Verification Method |
|---|---|---|---|
| REQ-01 | Accept location + disaster type/scenario | `frontend/src/app/assess/page.tsx`, `backend/app/api/v1/risk.py` | Pytest API test + Playwright E2E |
| REQ-02 | Analyze historical events & environmental observations | `backend/app/services/historical_engine.py`, `backend/app/api/v1/history.py` | Pytest unit/API test |
| REQ-03 | Identify elevated risk locations/periods | `backend/app/services/risk_engine.py`, `backend/app/services/anomaly_detector.py` | Pytest + historical backtest |
| REQ-04 | Visualize risk patterns & supporting evidence | `frontend/src/app/map/page.tsx`, `frontend/src/app/analytics/page.tsx` | Vitest + Playwright visual check |
| REQ-05 | Recommend preparedness actions from reference guidance | `data/references/`, `backend/app/services/preparedness_service.py`, `frontend/src/app/preparedness/page.tsx` | Pytest + Playwright E2E |
| REQ-06 | Explain factors contributing to risk (SHAP / feature attribution) | `backend/app/ml/explainer.py`, `frontend/src/features/risk/ExplanationPanel.tsx` | Pytest SHAP output test + UI test |
| REQ-07 | Separate historical patterns, forecasts, official warnings & hypothetical scenarios | `backend/app/schemas/risk.py`, `frontend/src/app/alerts/page.tsx`, `frontend/src/app/simulator/page.tsx` | Pytest schema checks + UI badge verification |
| REQ-08 | Handle incomplete/uncertain coverage sensibly (`insufficient_data`) | `backend/app/services/uncertainty_engine.py` | Pytest missing-data unit & API tests |
| REQ-09 | Backtest against every applicable historical event | `ml/training/backtest.py`, `ml/evaluation/historical_backtest_results.csv` | Automated backtesting script + Validation Center |
| REQ-10 | Meaningful hybrid ML + traditional AI + optional GenAI | `ml/training/train_models.py`, `backend/app/services/rag_assistant.py` | Model metrics evaluation + RAG test |
| REQ-11 | Three mandatory CSV datasets (`historical_events.csv`, `weather_observations.csv`, `locations.csv`) | `data/`, `scripts/build_datasets.py`, `backend/app/services/data_validator.py` | Pytest dataset schema/integrity tests |
| REQ-12 | Flood & Cyclone mandatory + extensible hazards with experimental labels | `backend/app/services/hazard_config.py`, `ml/training/train_models.py` | Pytest per-hazard verification |
| REQ-13 | 13 Complete Application Pages | `frontend/src/app/**/page.tsx` | Playwright route crawl + console error check |
| REQ-14 | Clean Light-Mode UI (no neon UIs) + light/dark support | `frontend/src/app/globals.css`, `frontend/src/hooks/useTheme.tsx` | Playwright computed style & screenshot review |
| REQ-15 | Mobile-first responsive (320px–1440px+) + touch targets >=44px | `frontend/src/components/layout/AppShell.tsx` | Playwright mobile emulation (320, 360, 375, 390, 430, 768, 1024, 1440) |
| REQ-16 | Progressive Web App (manifest, SW, offline fallback, cached guidance) | `frontend/public/manifest.json`, `frontend/public/sw.js`, `frontend/src/app/offline/page.tsx` | Manifest/SW check + Playwright offline route test |
| REQ-17 | Multilingual (`en`, `hi`, `or`, `te`) + WCAG 2.2 AA accessibility | `frontend/src/lib/i18n/`, `@axe-core/playwright` | Playwright axe scan + language switcher test |
| REQ-18 | Advanced features (similarity search, comparison, community score, PDF, anomalies, institution mode) | `backend/app/services/report_service.py`, `similarity_search.py`, `anomaly_detector.py` | Pytest PDF byte verification + E2E flow |
| REQ-19 | Security, RBAC, rate limits, prompt-injection protection, CSV validation | `backend/app/security/`, `backend/app/core/security.py` | Pytest unauthorized admin + bad input + prompt injection tests |
| REQ-20 | Responsible AI disclaimers & emergency triage guardrails | `frontend/src/components/common/ResponsibleAiBanner.tsx`, `backend/app/services/rag_assistant.py` | Pytest emergency prompt test + UI check |
