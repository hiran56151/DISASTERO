"""Repository & database seeding layer backed by SQLAlchemy + CSV datasets."""

from __future__ import annotations

import secrets
import uuid
from typing import Any

import pandas as pd
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.db_models import (
    AuditLogEntry,
    HistoricalEventRecord,
    LocationRecord,
    ModelVersionRecord,
    UserAccount,
    WeatherObservationRecord,
)


def _none_if_nan(val: Any) -> Any:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    return val


def seed_database_from_csv(db: Session, force_reload: bool = False) -> dict[str, int]:
    """Load mandatory CSVs into SQLite/PostgreSQL if empty or when forced."""
    settings = get_settings()
    existing_locs = db.scalar(select(func.count()).select_from(LocationRecord)) or 0
    if existing_locs > 0 and not force_reload:
        return {
            "locations": int(existing_locs),
            "events": int(db.scalar(select(func.count()).select_from(HistoricalEventRecord)) or 0),
            "observations": int(db.scalar(select(func.count()).select_from(WeatherObservationRecord)) or 0),
        }

    if force_reload:
        db.execute(delete(WeatherObservationRecord))
        db.execute(delete(HistoricalEventRecord))
        db.execute(delete(LocationRecord))
        db.commit()

    loc_df = pd.read_csv(settings.DATA_DIR / "locations.csv")
    evt_df = pd.read_csv(settings.DATA_DIR / "historical_events.csv")
    obs_df = pd.read_csv(settings.DATA_DIR / "weather_observations.csv")

    for r in loc_df.to_dict(orient="records"):
        db.add(
            LocationRecord(
                location_id=str(r["location_id"]),
                location_name=str(r["location_name"]),
                district=str(r["district"]),
                state=str(r["state"]),
                country=str(r["country"]),
                latitude=float(r["latitude"]),
                longitude=float(r["longitude"]),
                elevation_m=_none_if_nan(r.get("elevation_m")),
                distance_to_river_km=_none_if_nan(r.get("distance_to_river_km")),
                distance_to_coast_km=_none_if_nan(r.get("distance_to_coast_km")),
                population=int(r["population"]) if pd.notna(r.get("population")) else None,
                population_density=_none_if_nan(r.get("population_density")),
                drainage_capacity=_none_if_nan(r.get("drainage_capacity")),
                infrastructure_vulnerability=_none_if_nan(r.get("infrastructure_vulnerability")),
                shelter_count=int(r["shelter_count"]) if pd.notna(r.get("shelter_count")) else None,
                hospital_count=int(r["hospital_count"]) if pd.notna(r.get("hospital_count")) else None,
                vulnerability_index=_none_if_nan(r.get("vulnerability_index")),
                source=str(r["source"]),
                is_synthetic=bool(r["is_synthetic"]),
            )
        )
    db.flush()

    for r in evt_df.to_dict(orient="records"):
        db.add(
            HistoricalEventRecord(
                event_id=str(r["event_id"]),
                location_id=str(r["location_id"]),
                event_date=str(r["event_date"]),
                event_type=str(r["event_type"]),
                severity=str(r["severity"]),
                severity_score=float(r["severity_score"]),
                affected_population=int(r["affected_population"]) if pd.notna(r.get("affected_population")) else None,
                damage_estimate=_none_if_nan(r.get("damage_estimate")),
                duration_days=int(r["duration_days"]),
                source=str(r["source"]),
                source_url=_none_if_nan(r.get("source_url")),
                is_synthetic=bool(r["is_synthetic"]),
                data_quality=float(r["data_quality"]),
            )
        )
    db.flush()

    obs_objs = [
        WeatherObservationRecord(
            observation_id=str(r["observation_id"]),
            location_id=str(r["location_id"]),
            observation_date=str(r["observation_date"]),
            rainfall_mm=_none_if_nan(r.get("rainfall_mm")),
            rainfall_3day_mm=_none_if_nan(r.get("rainfall_3day_mm")),
            rainfall_7day_mm=_none_if_nan(r.get("rainfall_7day_mm")),
            wind_speed_kmh=_none_if_nan(r.get("wind_speed_kmh")),
            wind_gust_kmh=_none_if_nan(r.get("wind_gust_kmh")),
            temperature_c=_none_if_nan(r.get("temperature_c")),
            humidity_percent=_none_if_nan(r.get("humidity_percent")),
            atmospheric_pressure_hpa=_none_if_nan(r.get("atmospheric_pressure_hpa")),
            river_water_level_m=_none_if_nan(r.get("river_water_level_m")),
            soil_moisture=_none_if_nan(r.get("soil_moisture")),
            source=str(r["source"]),
            is_synthetic=bool(r["is_synthetic"]),
            data_quality=float(r["data_quality"]),
        )
        for r in obs_df.to_dict(orient="records")
    ]
    db.bulk_save_objects(obs_objs)

    # Seed default users if missing (public viewer + local demo admin if DEMO_ADMIN_PASSWORD configured or dev fallback)
    if db.scalar(select(func.count()).select_from(UserAccount)) == 0:
        demo_admin_pw = settings.DEMO_ADMIN_PASSWORD or (
            "DISASTEROAdmin!2026" if settings.APP_ENV != "production" else secrets.token_urlsafe(18)
        )
        db.add(
            UserAccount(
                user_id="usr-admin-01",
                email=settings.DEMO_ADMIN_EMAIL,
                display_name="Platform Administrator",
                role="admin",
                password_hash=hash_password(demo_admin_pw),
                preferred_language="en",
            )
        )
        db.add(
            UserAccount(
                user_id="usr-analyst-01",
                email="analyst@disastero.local",
                display_name="Preparedness Analyst",
                role="analyst",
                password_hash=hash_password("AnalystDemo!2026"),
                preferred_language="en",
            )
        )

    db.commit()
    return {
        "locations": len(loc_df),
        "events": len(evt_df),
        "observations": len(obs_df),
    }


def record_audit_log(
    db: Session,
    action: str,
    target: str,
    actor_email: str = "anonymous",
    actor_role: str = "public",
    status: str = "success",
    detail: str = "",
) -> None:
    db.add(
        AuditLogEntry(
            actor_email=actor_email,
            actor_role=actor_role,
            action=action,
            target=target,
            status=status,
            detail=detail[:1000],
        )
    )
    db.commit()


def sync_model_versions(db: Session, metrics_payload: dict[str, Any]) -> None:
    hazards = metrics_payload.get("hazards", {})
    version = metrics_payload.get("model_version", "2026.1.0")
    for hazard, info in hazards.items():
        vid = f"{hazard}-{version}"
        existing = db.get(ModelVersionRecord, vid)
        selected_metrics = info.get("selected_test_metrics", {})
        if not existing:
            db.add(
                ModelVersionRecord(
                    version_id=vid,
                    hazard_type=hazard,
                    algorithm=info.get("selected_model", "unknown"),
                    status=info.get("status", "experimental"),
                    f1_score=selected_metrics.get("f1_score"),
                    pr_auc=selected_metrics.get("pr_auc"),
                    notes=f"SHAP={info.get('shap_method')}, test_rows={info.get('test_rows')}",
                )
            )
        else:
            existing.algorithm = info.get("selected_model", existing.algorithm)
            existing.f1_score = selected_metrics.get("f1_score")
            existing.pr_auc = selected_metrics.get("pr_auc")
    db.commit()
