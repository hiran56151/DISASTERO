"""Public and operational REST v1 routes for DISASTERO."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.cache import cache
from app.core.config import get_settings
from app.core.database import database_status, get_db
from app.core.security import create_access_token, get_current_user_optional, verify_password
from app.integrations.alerts_adapter import ndma_sachet_adapter
from app.integrations.weather_adapter import nasa_power_adapter, open_meteo_adapter
from app.ml.predictor import model_registry
from app.models.db_models import (
    HistoricalEventRecord,
    LocationRecord,
    ModelVersionRecord,
    UserAccount,
    WeatherObservationRecord,
)
from app.repositories.data_repository import record_audit_log
from app.schemas.risk import (
    AssistantChatRequest,
    HistoricalEventOut,
    LocationOut,
    LoginRequest,
    PreparednessRequest,
    RiskAssessRequest,
    RiskAssessmentResponse,
    RiskCompareRequest,
    RiskSimulateRequest,
    SimulationComparisonResponse,
)
from app.services.hazard_config import HAZARD_SPECS
from app.services.historical_engine import compute_historical_summary, find_similar_historical_events
from app.services.preparedness_service import generate_preparedness_plan
from app.services.rag_assistant import answer_preparedness_query
from app.services.report_service import build_assessment_pdf
from app.services.risk_engine import _event_to_dict, _loc_to_dict, _obs_to_dict, assess_location_risk

router = APIRouter()


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, Any]:
    settings = get_settings()
    loc_cnt = db.scalar(select(func.count()).select_from(LocationRecord)) or 0
    evt_cnt = db.scalar(select(func.count()).select_from(HistoricalEventRecord)) or 0
    obs_cnt = db.scalar(select(func.count()).select_from(WeatherObservationRecord)) or 0
    flood_ready = model_registry.get_artifact("flood") is not None
    cyclone_ready = model_registry.get_artifact("cyclone") is not None
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database_connected": True,
        "database_mode": database_status["mode"],
        "database_note": database_status["note"] or None,
        "cache_backend": cache.backend_name,
        "records": {"locations": loc_cnt, "historical_events": evt_cnt, "weather_observations": obs_cnt},
        "models_loaded": {"flood": flood_ready, "cyclone": cyclone_ready},
        "integrations": {
            "open_meteo": "configured_public",
            "nasa_power": "configured_public",
            "ndma_sachet": "configured_public_rss",
            "llm_assistant": (
                f"{settings.LLM_PROVIDER}_configured"
                if (settings.GEMINI_API_KEY or settings.OPENAI_API_KEY)
                else "deterministic_rag_fallback"
            ),
        },
    }


@router.post("/auth/login")
def login(req: LoginRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    user = db.scalar(select(UserAccount).where(UserAccount.email == req.email.strip().lower()))
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    token = create_access_token(subject=user.user_id, role=user.role, email=user.email)
    record_audit_log(db, action="auth_login", target=user.email, actor_email=user.email, actor_role=user.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"user_id": user.user_id, "email": user.email, "display_name": user.display_name, "role": user.role},
    }


@router.get("/auth/me")
def get_me(user: dict[str, Any] | None = Depends(get_current_user_optional)) -> dict[str, Any]:
    if not user:
        return {"authenticated": False, "role": "public"}
    return {"authenticated": True, **user}


@router.get("/locations", response_model=list[LocationOut])
def list_locations(
    state: str | None = None,
    include_synthetic: bool = True,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[LocationOut]:
    stmt = select(LocationRecord)
    if state:
        stmt = stmt.where(LocationRecord.state.ilike(f"%{state}%"))
    if not include_synthetic:
        stmt = stmt.where(LocationRecord.is_synthetic.is_(False))
    rows = db.scalars(stmt.order_by(LocationRecord.state, LocationRecord.location_name).offset(offset).limit(limit)).all()
    return [LocationOut(**_loc_to_dict(r)) for r in rows]


@router.get("/locations/search", response_model=list[LocationOut])
def search_locations(
    q: str = Query(default="", max_length=100),
    db: Session = Depends(get_db),
) -> list[LocationOut]:
    term = q.strip()
    stmt = select(LocationRecord)
    if term:
        like = f"%{term}%"
        stmt = stmt.where(
            or_(
                LocationRecord.location_name.ilike(like),
                LocationRecord.district.ilike(like),
                LocationRecord.state.ilike(like),
                LocationRecord.location_id.ilike(like),
            )
        )
    rows = db.scalars(stmt.order_by(LocationRecord.is_synthetic, LocationRecord.location_name).limit(30)).all()
    return [LocationOut(**_loc_to_dict(r)) for r in rows]


@router.get("/disasters/types")
def list_disaster_types() -> list[dict[str, Any]]:
    return [
        {
            "hazard_type": spec.hazard_type,
            "display_name": spec.display_name,
            "support_status": spec.support_status,
            "description": spec.description,
            "weights": spec.weights,
            "key_features": spec.key_features,
        }
        for spec in HAZARD_SPECS.values()
    ]


@router.post("/risk/assess", response_model=RiskAssessmentResponse)
def assess_risk(req: RiskAssessRequest, db: Session = Depends(get_db)) -> RiskAssessmentResponse:
    try:
        return assess_location_risk(
            db=db,
            location_id=req.location_id,
            disaster_type=req.disaster_type,
            analysis_period=req.analysis_period,
            include_synthetic=req.include_synthetic,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/risk/simulate", response_model=SimulationComparisonResponse)
def simulate_risk(req: RiskSimulateRequest, db: Session = Depends(get_db)) -> SimulationComparisonResponse:
    try:
        baseline = assess_location_risk(db=db, location_id=req.location_id, disaster_type=req.disaster_type)
        simulated = assess_location_risk(
            db=db,
            location_id=req.location_id,
            disaster_type=req.disaster_type,
            overrides=req.overrides,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    delta = None
    if baseline.risk_index is not None and simulated.risk_index is not None:
        delta = round(simulated.risk_index - baseline.risk_index, 1)

    return SimulationComparisonResponse(
        baseline=baseline,
        simulated=simulated,
        delta_risk_index=delta,
        unrealistic_flags=simulated.data_coverage.out_of_distribution_flags,
        hypothetical_label="HYPOTHETICAL SCENARIO SIMULATION — NOT AN OFFICIAL FORECAST OR WARNING",
    )


@router.post("/risk/compare")
def compare_locations(req: RiskCompareRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    results: list[RiskAssessmentResponse] = []
    for lid in req.location_ids:
        try:
            results.append(
                assess_location_risk(
                    db=db,
                    location_id=lid,
                    disaster_type=req.disaster_type,
                    include_synthetic=req.include_synthetic,
                )
            )
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {"disaster_type": req.disaster_type, "comparisons": results}


@router.get("/history/events")
def get_historical_events(
    location_id: str | None = None,
    state: str | None = None,
    disaster_type: str | None = None,
    include_synthetic: bool = True,
    start_year: int | None = None,
    end_year: int | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    format: str = Query(default="json"),
    db: Session = Depends(get_db),
) -> Any:
    stmt = select(HistoricalEventRecord, LocationRecord).join(
        LocationRecord, HistoricalEventRecord.location_id == LocationRecord.location_id
    )
    if location_id:
        stmt = stmt.where(HistoricalEventRecord.location_id == location_id)
    if state:
        stmt = stmt.where(LocationRecord.state.ilike(f"%{state}%"))
    if disaster_type:
        stmt = stmt.where(HistoricalEventRecord.event_type == disaster_type)
    if not include_synthetic:
        stmt = stmt.where(HistoricalEventRecord.is_synthetic.is_(False))
    if start_year:
        stmt = stmt.where(HistoricalEventRecord.event_date >= f"{start_year}-01-01")
    if end_year:
        stmt = stmt.where(HistoricalEventRecord.event_date <= f"{end_year}-12-31")

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.execute(
        stmt.order_by(HistoricalEventRecord.event_date.desc()).offset(offset).limit(limit)
    ).all()
    items = [_event_to_dict(ev, loc) for ev, loc in rows]

    if format == "csv":
        import io
        import pandas as pd

        csv_buf = io.StringIO()
        pd.DataFrame(items).to_csv(csv_buf, index=False)
        return Response(
            content=csv_buf.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=disastero_historical_events.csv"},
        )

    return {"total": int(total), "limit": limit, "offset": offset, "events": items}


@router.get("/history/trends")
def get_historical_trends(
    location_id: str | None = None,
    disaster_type: str | None = None,
    include_synthetic: bool = True,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(HistoricalEventRecord, LocationRecord).join(
        LocationRecord, HistoricalEventRecord.location_id == LocationRecord.location_id
    )
    if location_id:
        stmt = stmt.where(HistoricalEventRecord.location_id == location_id)
    if not include_synthetic:
        stmt = stmt.where(HistoricalEventRecord.is_synthetic.is_(False))
    rows = db.execute(stmt).all()
    events = [_event_to_dict(ev, loc) for ev, loc in rows]
    summary = compute_historical_summary(events, disaster_type=disaster_type)

    # Compute location comparison leaderboard
    by_loc: dict[str, dict[str, Any]] = {}
    for ev in events:
        if disaster_type and ev["event_type"] != disaster_type:
            continue
        lid = ev["location_id"]
        entry = by_loc.setdefault(
            lid,
            {
                "location_id": lid,
                "location_name": ev["location_name"],
                "state": ev["state"],
                "event_count": 0,
                "real_count": 0,
                "synthetic_count": 0,
                "avg_severity": 0.0,
                "_scores": [],
            },
        )
        entry["event_count"] += 1
        entry["real_count"] += 0 if ev["is_synthetic"] else 1
        entry["synthetic_count"] += 1 if ev["is_synthetic"] else 0
        entry["_scores"].append(ev["severity_score"])

    loc_ranking = []
    for entry in by_loc.values():
        scores = entry.pop("_scores")
        entry["avg_severity"] = round(sum(scores) / len(scores), 1)
        loc_ranking.append(entry)
    loc_ranking.sort(key=lambda x: x["event_count"], reverse=True)

    return {**summary, "top_locations": loc_ranking[:10]}


@router.get("/history/similar")
def get_similar_events(
    location_id: str,
    disaster_type: str = "flood",
    limit: int = Query(default=5, ge=1, le=15),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    loc = db.get(LocationRecord, location_id)
    if not loc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found.")

    latest_obs = db.scalar(
        select(WeatherObservationRecord)
        .where(WeatherObservationRecord.location_id == location_id)
        .order_by(WeatherObservationRecord.observation_date.desc())
        .limit(1)
    )
    target_features: dict[str, float | None] = {
        "distance_to_coast_km": loc.distance_to_coast_km,
        **(_obs_to_dict(latest_obs) if latest_obs else {}),
    }

    # Join historical events with nearest observation
    ev_rows = db.execute(
        select(HistoricalEventRecord, LocationRecord).join(
            LocationRecord, HistoricalEventRecord.location_id == LocationRecord.location_id
        )
    ).all()

    obs_rows = db.scalars(select(WeatherObservationRecord)).all()
    obs_by_key = {(o.location_id, o.observation_date): _obs_to_dict(o) for o in obs_rows}

    joined: list[dict[str, Any]] = []
    for ev, eloc in ev_rows:
        ed = _event_to_dict(ev, eloc)
        obs = obs_by_key.get((ev.location_id, ev.event_date), {})
        ed.update(
            {
                "rainfall_3day_mm": obs.get("rainfall_3day_mm"),
                "wind_speed_kmh": obs.get("wind_speed_kmh"),
                "atmospheric_pressure_hpa": obs.get("atmospheric_pressure_hpa"),
                "river_water_level_m": obs.get("river_water_level_m"),
                "soil_moisture": obs.get("soil_moisture"),
                "temperature_c": obs.get("temperature_c"),
                "distance_to_coast_km": eloc.distance_to_coast_km,
            }
        )
        joined.append(ed)

    matches = find_similar_historical_events(target_features, disaster_type, joined, limit=limit)
    return {
        "location_id": location_id,
        "location_name": loc.location_name,
        "disaster_type": disaster_type,
        "similar_events": matches,
    }


@router.get("/weather/observations")
async def get_weather_observations(
    location_id: str,
    limit: int = Query(default=60, ge=1, le=300),
    include_nasa_power: bool = False,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    loc = db.get(LocationRecord, location_id)
    if not loc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found.")

    rows = db.scalars(
        select(WeatherObservationRecord)
        .where(WeatherObservationRecord.location_id == location_id)
        .order_by(WeatherObservationRecord.observation_date.desc())
        .limit(limit)
    ).all()
    nasa_data = None
    if include_nasa_power:
        nasa_data = await nasa_power_adapter.get_recent_daily_observations(loc.latitude, loc.longitude)

    return {
        "location_id": location_id,
        "location_name": loc.location_name,
        "observations": [_obs_to_dict(r) for r in rows],
        "nasa_power_archive": nasa_data,
    }


@router.get("/weather/forecast")
async def get_weather_forecast(location_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    loc = db.get(LocationRecord, location_id)
    if not loc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found.")
    forecast = await open_meteo_adapter.get_forecast_and_current(loc.latitude, loc.longitude)
    return {"location_id": location_id, "location_name": loc.location_name, **forecast}


@router.get("/alerts")
async def get_official_alerts(state: str | None = None) -> dict[str, Any]:
    return await ndma_sachet_adapter.fetch_official_alerts(state_filter=state)


@router.post("/preparedness/generate")
def generate_preparedness(req: PreparednessRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    loc = db.get(LocationRecord, req.location_id)
    if not loc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Location not found.")
    return generate_preparedness_plan(req, location_name=loc.location_name, state=loc.state)


@router.post("/assistant/chat")
async def assistant_chat(req: AssistantChatRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    return await answer_preparedness_query(
        db=db,
        message=req.message,
        location_id=req.location_id,
        disaster_type=req.disaster_type,
    )


@router.get("/models/metrics")
def get_model_metrics() -> dict[str, Any]:
    settings = get_settings()
    path = settings.ML_DIR / "evaluation" / "model_metrics.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Model metrics artifact not found.")
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/models/backtesting")
def get_model_backtesting(
    hazard_type: str | None = None,
    only_real: bool = False,
    limit: int = Query(default=150, ge=1, le=600),
) -> dict[str, Any]:
    import pandas as pd

    settings = get_settings()
    sum_path = settings.ML_DIR / "evaluation" / "validation_summary.json"
    csv_path = settings.ML_DIR / "evaluation" / "historical_backtest_results.csv"
    if not sum_path.exists() or not csv_path.exists():
        raise HTTPException(status_code=404, detail="Backtesting evaluation artifacts not found.")

    summary = json.loads(sum_path.read_text(encoding="utf-8"))
    df = pd.read_csv(csv_path)
    if hazard_type:
        df = df[df["hazard_type"] == hazard_type]
    if only_real:
        df = df[~df["is_synthetic"].astype(bool)]
    cases = df.sort_values("target_date", ascending=False).head(limit).fillna("").to_dict(orient="records")
    return {"summary": summary, "cases": cases}


@router.get("/models/versions")
def get_model_versions(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(ModelVersionRecord).order_by(ModelVersionRecord.hazard_type)).all()
    return [
        {
            "version_id": r.version_id,
            "hazard_type": r.hazard_type,
            "algorithm": r.algorithm,
            "status": r.status,
            "f1_score": r.f1_score,
            "pr_auc": r.pr_auc,
            "trained_at": r.trained_at.isoformat() if r.trained_at else None,
            "notes": r.notes,
        }
        for r in rows
    ]


@router.get("/data/quality")
def get_data_quality() -> dict[str, Any]:
    settings = get_settings()
    eda_path = settings.DATA_DIR / "processed" / "eda_summary.json"
    if not eda_path.exists():
        raise HTTPException(status_code=404, detail="EDA summary artifact not found.")
    return json.loads(eda_path.read_text(encoding="utf-8"))


@router.get("/data/sources")
def get_data_sources(db: Session = Depends(get_db)) -> dict[str, Any]:
    loc_sources = db.scalars(select(LocationRecord.source).distinct()).all()
    evt_sources = db.scalars(select(HistoricalEventRecord.source).distinct()).all()
    obs_sources = db.scalars(select(WeatherObservationRecord.source).distinct()).all()
    return {
        "locations_sources": sorted(set(loc_sources)),
        "historical_events_sources": sorted(set(evt_sources)),
        "weather_observations_sources": sorted(set(obs_sources)),
        "external_feeds": [
            {"name": "Open-Meteo Forecast & Flood API", "license": "CC BY 4.0", "auth_required": False},
            {"name": "NASA POWER Temporal API", "license": "Public Domain / NASA", "auth_required": False},
            {"name": "NDMA SACHET CAP RSS", "license": "Official Govt Public Feed", "auth_required": False},
        ],
    }


@router.post("/reports/generate")
def generate_pdf_report(req: RiskAssessRequest, db: Session = Depends(get_db)) -> StreamingResponse:
    try:
        assessment = assess_location_risk(
            db=db,
            location_id=req.location_id,
            disaster_type=req.disaster_type,
            analysis_period=req.analysis_period,
            include_synthetic=req.include_synthetic,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    pdf_bytes = build_assessment_pdf(assessment)
    filename = f"disastero_{req.location_id}_{req.disaster_type}.pdf".lower()
    return StreamingResponse(
        iter([pdf_bytes]),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
