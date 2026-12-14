# External APIs & Credential Configuration Guide

DISASTERO is designed to operate its full core workflow locally in **Demonstration & Offline-Resilient Mode without any paid API keys**. External adapters use explicit provider interfaces and degrade cleanly when credentials are absent or external endpoints are unreachable.

## 1. Integration Matrix & Access Verification

| Service | Purpose | Auth Required? | Attribution / Rate Limits / Notes |
|---|---|---|---|
| **Open-Meteo Forecast & Flood API** | Current observations, 7-day forecast, GloFAS river discharge proxy | No (Free non-commercial tier) | CC BY 4.0 attribution to Open-Meteo required; free tier limits: 600 calls/min, 5,000/hr, 10,000/day (`https://open-meteo.com/en/terms`). Commercial usage requires a paid Open-Meteo customer key. |
| **NASA POWER Temporal API** | Historical daily meteorological observations (`T2M`, `PRECTOTCORR`, `WS10M`, `RH2M`, `PS`) | No (Public API) | Public domain / NASA Earth Science data with attribution (`https://power.larc.nasa.gov/docs/services/api/`). |
| **NDMA SACHET CAP RSS Feed** | Official Indian multi-hazard alerts (IMD, CWC, INCOIS, SDMAs) | No for public RSS (`rss_india.xml`) | Public Common Alerting Protocol (CAP 1.2) feed (`https://sachet.ndma.gov.in/cap_public_website/rss/rss_india.xml`). If unreachable or offline, DISASTERO displays `"Official alert feed unavailable"` and never fabricates alerts. Direct `api.imd.gov.in` requires institutional whitelisting/authorization. |
| **Google Gemini API** | Optional natural-language polish for the RAG Preparedness Assistant | **Optional (`GEMINI_API_KEY`)** | Free tier available at https://aistudio.google.com/apikey. Without this key, the assistant uses deterministic grounded RAG search over verified reference files and backend telemetry. |
| **OpenAI API** | Alternative optional LLM provider for RAG Assistant | **Optional (`OPENAI_API_KEY`)** | Paid usage (`https://platform.openai.com/api-keys`). Only used if `LLM_PROVIDER=openai`. |
| **OpenStreetMap Raster Tiles** | Clean light-mode basemap tiles for MapLibre GL JS (2D & 3D) | No | OpenStreetMap attribution required; subject to tile usage policies. Optional `NEXT_PUBLIC_MAPTILER_API_KEY` supported (`https://cloud.maptiler.com/account/keys/`). If tiles fail to load, an interactive coordinate SVG & tabular fallback activates automatically. |

## 2. Consolidated Optional Credential Setup

### AI Assistant LLM Polish (Optional)
- **Environment Variable:** `GEMINI_API_KEY` (or `OPENAI_API_KEY` with `LLM_PROVIDER=openai`)
- **Why Needed:** Enhances grounded conversational phrasing in the AI Preparedness Assistant. Risk scoring, ML inference, SHAP explanations, historical analysis, PDF generation, and RAG retrieval all function without it.
- **Official Portal:** https://aistudio.google.com/apikey (free tier available subject to Google AI Studio terms)
- **Local Setup:** Add `GEMINI_API_KEY=your_key_here` to `backend/.env` (never in frontend files or Git).

### MapTiler Production Map Tiles (Optional)
- **Environment Variable:** `NEXT_PUBLIC_MAPTILER_API_KEY`
- **Why Needed:** Optional high-SLA commercial vector map tiles for production deployments. Free CARTO Positron light tiles + OSM attribution work out of the box locally.
- **Official Portal:** https://cloud.maptiler.com/account/keys/ (free developer tier available)

### Production Database & Cache (Optional locally)
- **Environment Variables:** `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET`
- **Local Defaults:** SQLite (`sqlite:///./data/disastero.db`), in-memory TTL cache, and auto-generated development JWT secret work with zero configuration. In production (`APP_ENV=production`), configure managed PostgreSQL/PostGIS and a strong random `JWT_SECRET`.
