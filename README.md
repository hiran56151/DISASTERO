# DISASTERO

**Tagline:** *Understand Risk. Prepare Smarter. Protect Lives.*

DISASTERO is a full-stack, explainable disaster risk and preparedness intelligence platform focused on India's flood- and cyclone-prone regions (Odisha, Andhra Pradesh, West Bengal, Tamil Nadu, Kerala, Assam, and Maharashtra), designed with an extensible modular architecture and a clean, accessible, light-mode-first civic interface.

> **Responsible AI & Safety Notice:** DISASTERO provides historical risk analysis, scenario-based intelligence, and general preparedness guidance. It is not a substitute for official disaster warnings or emergency instructions. Always follow guidance from authorized disaster management agencies (NDMA, SDMA, DDMA, IMD) and emergency services (`112` / `108`).

---

## Core Capabilities
- **Hybrid AI Risk Engine:** Separate chronological ML pipelines (`RandomForest`, `XGBoost`, `GradientBoosting`, `LogisticRegression`) for Flood and Cyclone (plus experimental models for Extreme Rainfall, Heatwave, and Landslide) trained strictly on pre-event features with zero target leakage.
- **Explainable AI (SHAP):** Per-assessment SHAP feature contributions (`TreeExplainer` / `LinearExplainer`), environmental anomaly z-scores, historical similarity search, and transparent `0–100` component indicators (`Weather`, `Historical`, `Vulnerability`, `Exposure`).
- **Explicit Uncertainty & Provenance:** Preserves `NULL` values for unverified real-world municipal attributes (`shelter_count`, `hospital_count`, `drainage_capacity`), refuses confident scores (`insufficient_data`) when critical fields are missing, and cleanly tags `Verified Real Record` vs `Synthetic (Seed 42)`.
- **Live Public Integrations + Honest Fallbacks:** Connects to Open-Meteo (CC BY 4.0 forecast & flood discharge), NASA POWER (historical satellite meteorological archive), and NDMA SACHET CAP RSS (official Indian disaster bulletins), gracefully falling back without fabricating data if offline or unreachable.
- **13 Full Pages + PWA Offline Library:** Landing, Intelligence Dashboard, Risk Assessment & Multi-Location Comparison, Interactive MapLibre Geospatial Map (with accessible SVG/table fallback), Historical Analytics + CSV Export, What-If Scenario Simulator, Household/Institution Preparedness Planner, RAG AI Assistant (with `GEMINI_API_KEY` optional + deterministic fallback), Official Alerts Center, Model Validation Center, Data Transparency Center, Settings (`en`, `hi`, `or`, `te`), and RBAC-protected Admin Console.

---

## Quick Local Startup (Zero Paid API Keys Required)

### 1. Generate Datasets, Train ML Models & Run Backtesting
```powershell
& ".\backend\.venv\Scripts\python.exe" scripts/build_datasets.py
& ".\backend\.venv\Scripts\python.exe" ml/training/train_and_backtest.py
```

### 2. Start Backend API (`http://127.0.0.1:8000`)
```powershell
cd backend
& ".\.venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000
```

### 3. Start Frontend App (`http://127.0.0.1:3000`)
```powershell
cd frontend
npm install
npm run build
npm run start
```

Or launch with Docker Compose:
```bash
docker compose up --build
```

---

## Documentation Index
- [ARCHITECTURE.md](ARCHITECTURE.md) — System design, data flows, and safety boundaries
- [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) — Phased execution roadmap
- [REQUIREMENTS_TRACEABILITY.md](REQUIREMENTS_TRACEABILITY.md) — Complete requirement-to-code mapping
- [API_SETUP.md](API_SETUP.md) — External API licensing, public endpoints, and optional credentials
- [DATA_DICTIONARY.md](DATA_DICTIONARY.md) — Schemas for `locations.csv`, `historical_events.csv`, and `weather_observations.csv`
- [ASSUMPTIONS.md](ASSUMPTIONS.md) — Modeling assumptions and calibration limitations
- [MODEL_CARD.md](MODEL_CARD.md) — Observed ML metrics, real vs synthetic backtesting, and limitations
- [SECURITY.md](SECURITY.md) — Argon2/JWT RBAC, input sanitization, prompt-injection defense
- [TEST_REPORT.md](TEST_REPORT.md) — Verified automated test, mobile, accessibility, and build results
- [DEPLOYMENT.md](DEPLOYMENT.md) — Local, Docker, and cloud hosting instructions
- [DEMO_SCRIPT.md](DEMO_SCRIPT.md) — 5-minute demonstration walkthrough
