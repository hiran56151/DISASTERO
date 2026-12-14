"""Hybrid AI Risk Intelligence Engine combining ML inference, SHAP, transparent scoring, and uncertainty."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ml.predictor import model_registry
from app.models.db_models import HistoricalEventRecord, LocationRecord, WeatherObservationRecord
from app.schemas.risk import (
    ContributingFactor,
    HistoricalEventOut,
    LocationOut,
    RiskAssessmentResponse,
    SimulationOverrides,
    SubScores,
)
from app.services.hazard_config import FEATURE_LABELS, HAZARD_SPECS
from app.services.historical_engine import compute_historical_summary, detect_environmental_anomalies
from app.services.uncertainty_engine import evaluate_data_coverage

RESPONSIBLE_DISCLAIMER = (
    "DISASTERO provides historical risk analysis, scenario-based intelligence and general preparedness guidance. "
    "It is not a substitute for official disaster warnings or emergency instructions. Always follow guidance from "
    "authorized disaster management agencies (NDMA, SDMA, DDMA, IMD)."
)


def _loc_to_dict(loc: LocationRecord) -> dict[str, Any]:
    return {
        "location_id": loc.location_id,
        "location_name": loc.location_name,
        "district": loc.district,
        "state": loc.state,
        "country": loc.country,
        "latitude": loc.latitude,
        "longitude": loc.longitude,
        "elevation_m": loc.elevation_m,
        "distance_to_river_km": loc.distance_to_river_km,
        "distance_to_coast_km": loc.distance_to_coast_km,
        "population": loc.population,
        "population_density": loc.population_density,
        "drainage_capacity": loc.drainage_capacity,
        "infrastructure_vulnerability": loc.infrastructure_vulnerability,
        "shelter_count": loc.shelter_count,
        "hospital_count": loc.hospital_count,
        "vulnerability_index": loc.vulnerability_index,
        "source": loc.source,
        "is_synthetic": loc.is_synthetic,
    }


def _event_to_dict(ev: HistoricalEventRecord, loc: LocationRecord | None = None) -> dict[str, Any]:
    return {
        "event_id": ev.event_id,
        "location_id": ev.location_id,
        "location_name": loc.location_name if loc else ev.location_id,
        "state": loc.state if loc else "",
        "event_date": ev.event_date,
        "event_type": ev.event_type,
        "severity": ev.severity,
        "severity_score": ev.severity_score,
        "affected_population": ev.affected_population,
        "damage_estimate": ev.damage_estimate,
        "duration_days": ev.duration_days,
        "source": ev.source,
        "source_url": ev.source_url,
        "is_synthetic": ev.is_synthetic,
        "data_quality": ev.data_quality,
    }


def _obs_to_dict(obs: WeatherObservationRecord) -> dict[str, Any]:
    return {
        "observation_id": obs.observation_id,
        "location_id": obs.location_id,
        "observation_date": obs.observation_date,
        "rainfall_mm": obs.rainfall_mm,
        "rainfall_3day_mm": obs.rainfall_3day_mm,
        "rainfall_7day_mm": obs.rainfall_7day_mm,
        "wind_speed_kmh": obs.wind_speed_kmh,
        "wind_gust_kmh": obs.wind_gust_kmh,
        "temperature_c": obs.temperature_c,
        "humidity_percent": obs.humidity_percent,
        "atmospheric_pressure_hpa": obs.atmospheric_pressure_hpa,
        "river_water_level_m": obs.river_water_level_m,
        "soil_moisture": obs.soil_moisture,
        "source": obs.source,
        "is_synthetic": obs.is_synthetic,
        "data_quality": obs.data_quality,
    }


def _risk_category(score: float | None) -> str:
    if score is None:
        return "Unknown"
    if score >= 80.0:
        return "Critical"
    if score >= 60.0:
        return "High"
    if score >= 30.0:
        return "Moderate"
    return "Low"


def _compute_weather_subscore(hazard: str, features: dict[str, float | None]) -> float:
    def _v(key: str, default: float) -> float:
        val = features.get(key)
        return default if val is None else float(val)

    if hazard in ("flood", "coastal_flooding"):
        r1 = min(_v("rainfall_mm", 0.0) / 180.0, 1.0)
        r3 = min(_v("rainfall_3day_mm", 0.0) / 300.0, 1.0)
        riv = min(_v("river_water_level_m", 1.5) / 9.5, 1.0)
        soil = min(_v("soil_moisture", 0.35), 1.0)
        return round((0.25 * r1 + 0.30 * r3 + 0.30 * riv + 0.15 * soil) * 100.0, 2)
    if hazard in ("cyclone", "storm_surge"):
        wind = min(_v("wind_speed_kmh", 15.0) / 155.0, 1.0)
        gust = min(_v("wind_gust_kmh", 20.0) / 195.0, 1.0)
        pdrop = min(max(1012.0 - _v("atmospheric_pressure_hpa", 1010.0), 0.0) / 50.0, 1.0)
        rain = min(_v("rainfall_mm", 0.0) / 220.0, 1.0)
        return round((0.35 * wind + 0.25 * gust + 0.30 * pdrop + 0.10 * rain) * 100.0, 2)
    if hazard == "heatwave":
        temp = min(max(_v("temperature_c", 30.0) - 34.0, 0.0) / 14.0, 1.0)
        dry = max(0.0, 1.0 - _v("humidity_percent", 60.0) / 85.0)
        return round((0.75 * temp + 0.25 * dry) * 100.0, 2)
    if hazard == "landslide":
        r3 = min(_v("rainfall_3day_mm", 0.0) / 260.0, 1.0)
        r7 = min(_v("rainfall_7day_mm", 0.0) / 480.0, 1.0)
        soil = min(_v("soil_moisture", 0.35), 1.0)
        return round((0.40 * r3 + 0.30 * r7 + 0.30 * soil) * 100.0, 2)
    # extreme_rainfall or fallback
    r1 = min(_v("rainfall_mm", 0.0) / 180.0, 1.0)
    r3 = min(_v("rainfall_3day_mm", 0.0) / 300.0, 1.0)
    return round((0.55 * r1 + 0.45 * r3) * 100.0, 2)


def _compute_vulnerability_and_exposure(
    hazard: str,
    loc: dict[str, Any],
    drainage_override: float | None = None,
    exposure_mult: float = 1.0,
) -> tuple[float, float]:
    vuln_idx = float(loc.get("vulnerability_index") or 0.55)
    infra = float(loc.get("infrastructure_vulnerability") or vuln_idx)
    drainage = drainage_override if drainage_override is not None else loc.get("drainage_capacity")
    drainage_penalty = (1.0 - float(drainage)) if drainage is not None else 0.55

    elev = float(loc.get("elevation_m") or 20.0)
    river_d = float(loc.get("distance_to_river_km") or 10.0)
    coast_d = float(loc.get("distance_to_coast_km") or 80.0)

    if hazard == "flood":
        geo_vuln = max(0.0, 1.0 - elev / 80.0) * 0.45 + max(0.0, 1.0 - river_d / 12.0) * 0.55
        vuln_score = (0.35 * vuln_idx + 0.25 * infra + 0.20 * drainage_penalty + 0.20 * geo_vuln) * 100.0
    elif hazard in ("cyclone", "storm_surge", "coastal_flooding"):
        coast_vuln = max(0.0, 1.0 - coast_d / 60.0)
        low_elev = max(0.0, 1.0 - elev / 30.0)
        vuln_score = (0.35 * vuln_idx + 0.40 * coast_vuln + 0.25 * low_elev) * 100.0
    elif hazard == "landslide":
        slope_proxy = min(elev / 900.0, 1.0)
        vuln_score = (0.45 * vuln_idx + 0.55 * slope_proxy) * 100.0
    else:
        vuln_score = (0.55 * vuln_idx + 0.45 * infra) * 100.0

    pop_density = float(loc.get("population_density") or 400.0)
    pop = float(loc.get("population") or 500000.0)
    density_norm = min(np.log1p(pop_density) / np.log1p(25000.0), 1.0)
    pop_norm = min(np.log1p(pop) / np.log1p(12000000.0), 1.0)
    exposure_raw = (0.6 * density_norm + 0.4 * pop_norm) * exposure_mult * 100.0

    return round(float(np.clip(vuln_score, 0.0, 100.0)), 2), round(float(np.clip(exposure_raw, 0.0, 100.0)), 2)


def _baseline_recommendations(hazard: str, category: str) -> list[str]:
    if hazard in ("cyclone", "storm_surge"):
        base = [
            "Verify nearest official Cyclone Shelter location and non-coastal routes through local DDMA/Panchayat.",
            "Secure loose rooftop sheets, outdoor structures, and backup power ahead of storm warnings.",
            "Keep 72-hour potable water, dry rations, medicines, torch, and battery radio ready.",
        ]
    elif hazard == "heatwave":
        base = [
            "Schedule outdoor activity outside 11:00–16:00 IST peak heat hours and maintain ORS hydration kits.",
            "Inspect cooling stations and vulnerable resident outreach plans for elderly and outdoor workers.",
        ]
    elif hazard == "landslide":
        base = [
            "Inspect hillside catchwater drains and monitor for soil cracks, bulging slopes, or muddy stream changes.",
            "Prepare early relocation to stable open terrain away from steep valleys during Red/Orange rain alerts.",
        ]
    else:
        base = [
            "Clear local storm drains and elevate electrical panels, drinking water reserves, and vital documents.",
            "Keep a 72-hour household/institutional emergency kit and verify local Emergency Operations Center contacts (112 / 1077).",
            "Monitor official IMD rainfall alerts and CWC river gauge bulletins before travel across low-lying corridors.",
        ]
    if category in ("High", "Critical"):
        base.insert(0, "Elevated historical/scenario risk pattern detected: review readiness checklist immediately and track official NDMA SACHET alerts.")
    return base


def assess_location_risk(
    db: Session,
    location_id: str,
    disaster_type: str = "flood",
    analysis_period: str | None = None,
    include_synthetic: bool = True,
    overrides: SimulationOverrides | None = None,
) -> RiskAssessmentResponse:
    loc_rec = db.get(LocationRecord, location_id)
    if not loc_rec:
        raise ValueError(f"Location '{location_id}' not found.")

    loc = _loc_to_dict(loc_rec)
    spec = HAZARD_SPECS.get(disaster_type, HAZARD_SPECS["flood"])

    # Query historical events for this location
    evt_stmt = select(HistoricalEventRecord).where(HistoricalEventRecord.location_id == location_id)
    if not include_synthetic:
        evt_stmt = evt_stmt.where(HistoricalEventRecord.is_synthetic.is_(False))
    evt_recs = db.scalars(evt_stmt.order_by(HistoricalEventRecord.event_date.desc())).all()
    all_loc_events = [_event_to_dict(e, loc_rec) for e in evt_recs]
    hazard_events = [e for e in all_loc_events if e["event_type"] == disaster_type]

    # Query weather observations
    obs_stmt = select(WeatherObservationRecord).where(WeatherObservationRecord.location_id == location_id)
    if analysis_period:
        obs_stmt = obs_stmt.where(WeatherObservationRecord.observation_date.startswith(analysis_period))
    obs_recs = db.scalars(obs_stmt.order_by(WeatherObservationRecord.observation_date.desc()).limit(250)).all()
    if not obs_recs and analysis_period:
        obs_recs = db.scalars(
            select(WeatherObservationRecord)
            .where(WeatherObservationRecord.location_id == location_id)
            .order_by(WeatherObservationRecord.observation_date.desc())
            .limit(250)
        ).all()

    obs_dicts = [_obs_to_dict(o) for o in obs_recs]
    latest_obs = obs_dicts[0] if obs_dicts else None

    is_sim = overrides is not None
    effective_obs = dict(latest_obs) if latest_obs else {}
    unrealistic_flags: list[str] = []

    if overrides is not None:
        ov_data = overrides.model_dump(exclude_none=True)
        for field in (
            "rainfall_mm",
            "rainfall_3day_mm",
            "rainfall_7day_mm",
            "wind_speed_kmh",
            "wind_gust_kmh",
            "temperature_c",
            "river_water_level_m",
            "soil_moisture",
        ):
            if field in ov_data:
                effective_obs[field] = ov_data[field]
        if "rainfall_duration_days" in ov_data and "rainfall_mm" in ov_data and "rainfall_3day_mm" not in ov_data:
            dur = ov_data["rainfall_duration_days"]
            effective_obs["rainfall_3day_mm"] = round(float(ov_data["rainfall_mm"]) * min(dur, 3) * 0.85, 1)
            effective_obs["rainfall_7day_mm"] = round(float(ov_data["rainfall_mm"]) * min(dur, 7) * 0.72, 1)

        # Physical sanity & out-of-range checks on overrides
        for field, (lo, hi) in spec.realistic_bounds.items():
            if field in effective_obs and effective_obs[field] is not None:
                val = float(effective_obs[field])
                if val < lo or val > hi:
                    unrealistic_flags.append(
                        f"Simulated {FEATURE_LABELS.get(field, field)} ({val}) exceeds realistic regional bounds [{lo}, {hi}]."
                    )
        if effective_obs.get("rainfall_mm", 0) and effective_obs.get("rainfall_3day_mm") is not None:
            if float(effective_obs["rainfall_3day_mm"]) < float(effective_obs["rainfall_mm"]):
                unrealistic_flags.append("3-day cumulative rainfall is lower than 24h rainfall (inconsistent scenario).")

    # Assemble feature dict for ML & scoring
    obs_date_str = str(effective_obs.get("observation_date") or date.today().isoformat())
    obs_dt_obj = date.fromisoformat(obs_date_str)
    cutoff_90 = (obs_dt_obj - timedelta(days=90)).isoformat()
    cutoff_365 = (obs_dt_obj - timedelta(days=365)).isoformat()
    month_num = int(obs_date_str[5:7]) if len(obs_date_str) >= 7 else date.today().month
    features: dict[str, float | None] = {
        "rainfall_mm": effective_obs.get("rainfall_mm"),
        "rainfall_3day_mm": effective_obs.get("rainfall_3day_mm"),
        "rainfall_7day_mm": effective_obs.get("rainfall_7day_mm"),
        "wind_speed_kmh": effective_obs.get("wind_speed_kmh"),
        "wind_gust_kmh": effective_obs.get("wind_gust_kmh"),
        "temperature_c": effective_obs.get("temperature_c"),
        "humidity_percent": effective_obs.get("humidity_percent"),
        "atmospheric_pressure_hpa": effective_obs.get("atmospheric_pressure_hpa"),
        "river_water_level_m": effective_obs.get("river_water_level_m"),
        "soil_moisture": effective_obs.get("soil_moisture"),
        "elevation_m": loc.get("elevation_m"),
        "distance_to_river_km": loc.get("distance_to_river_km"),
        "distance_to_coast_km": loc.get("distance_to_coast_km"),
        "population_density": loc.get("population_density"),
        "vulnerability_index": loc.get("vulnerability_index"),
        "month_sin": float(np.sin(2 * np.pi * month_num / 12.0)),
        "month_cos": float(np.cos(2 * np.pi * month_num / 12.0)),
        "prior_90d_events": float(len([e for e in all_loc_events if cutoff_90 <= e["event_date"] < obs_date_str])),
        "prior_365d_events": float(len([e for e in all_loc_events if cutoff_365 <= e["event_date"] < obs_date_str])),
    }

    ml_result = model_registry.predict_and_explain(disaster_type, features)
    ood_flags = list(set(ml_result.get("ood_flags", []) + unrealistic_flags))

    coverage = evaluate_data_coverage(
        disaster_type=disaster_type,
        location=loc,
        latest_obs=effective_obs if effective_obs else None,
        events=all_loc_events,
        ood_flags=ood_flags,
        is_simulation=is_sim,
    )

    hist_summary = compute_historical_summary(all_loc_events, disaster_type=disaster_type)
    anomaly_summary = detect_environmental_anomalies(effective_obs if effective_obs else None, obs_dicts)

    missing_info: list[str] = []
    if coverage.missing_fields:
        missing_info.append(f"{len(coverage.missing_fields)} fields missing or unverified: {', '.join(coverage.missing_fields[:6])}")
    if not is_sim and latest_obs:
        missing_info.append("Historical CSV snapshot does not replace live real-time weather/river gauge telemetry.")

    limitations = [
        "Risk Index (0–100) measures multi-factor risk indicators, not a statistical probability of disaster occurrence.",
        f"Preparedness and historical analysis includes {coverage.real_events_count} verified real event(s) and {coverage.synthetic_events_count} seeded synthetic event(s) for this location.",
    ]
    if spec.support_status == "experimental":
        limitations.append(f"'{spec.display_name}' model is currently marked EXPERIMENTAL due to smaller historical sample density.")
    if ood_flags:
        limitations.extend(ood_flags)

    sources = [loc["source"]]
    if latest_obs:
        sources.append(latest_obs["source"])
    if ml_result.get("available"):
        sources.append(f"DISASTERO ML Engine {ml_result['model_version']}")

    # Refuse confident numeric score when data coverage is insufficient
    if coverage.status == "insufficient_data":
        return RiskAssessmentResponse(
            assessment_id=f"ASM-{uuid.uuid4().hex[:10].upper()}",
            location=LocationOut(**loc),
            disaster_type=disaster_type,
            assessment_mode="hypothetical_simulation" if is_sim else "historical_analysis",
            hazard_support_status=spec.support_status,
            status="insufficient_data",
            risk_index=None,
            risk_category="Unknown",
            is_hypothetical=is_sim,
            sub_scores=None,
            contributing_factors=[],
            supporting_evidence={
                "latest_observation": effective_obs or None,
                "historical_summary": hist_summary,
                "reason": "Insufficient hazard observations or unsupported hazard model; score withheld to avoid false confidence.",
            },
            historical_references=[HistoricalEventOut(**e) for e in hazard_events[:6]],
            anomaly_summary=anomaly_summary,
            data_coverage=coverage,
            missing_information=missing_info,
            model_version=ml_result.get("model_version", "unavailable"),
            explanation_method="Withheld due to insufficient data coverage",
            source_attribution=list(dict.fromkeys(sources)),
            assessment_timestamp=datetime.now(timezone.utc).isoformat(),
            preparedness_recommendations=_baseline_recommendations(disaster_type, "Unknown"),
            limitations=limitations + ["Assessment returned 'insufficient_data' because critical observation/hazard inputs are missing."],
            disclaimer=RESPONSIBLE_DISCLAIMER,
        )

    # Calculate transparent sub-scores
    weather_raw = _compute_weather_subscore(disaster_type, features)
    ml_prob = ml_result.get("probability")
    hazard_weather_score = (
        round(float(0.55 * weather_raw + 0.45 * (ml_prob * 100.0)), 2) if ml_prob is not None else weather_raw
    )

    # Historical pattern sub-score (frequency + mean severity)
    freq_component = min(len(hazard_events) / 6.0, 1.0) * 60.0
    mean_sev = float(hist_summary.get("mean_severity_score") or 40.0) if hazard_events else 25.0
    historical_score = round(float(np.clip(freq_component + 0.4 * mean_sev, 0.0, 100.0)), 2)

    vuln_score, exposure_score = _compute_vulnerability_and_exposure(
        disaster_type,
        loc,
        drainage_override=overrides.drainage_capacity if overrides else None,
        exposure_mult=overrides.population_exposure_multiplier if overrides else 1.0,
    )

    w = spec.weights
    composite = (
        w["weather"] * hazard_weather_score
        + w["historical"] * historical_score
        + w["vulnerability"] * vuln_score
        + w["exposure"] * exposure_score
    )
    risk_index = round(float(np.clip(composite, 0.0, 100.0)), 1)
    category = _risk_category(risk_index)

    factors = [ContributingFactor(**f) for f in ml_result.get("shap_factors", [])]
    if not factors:
        # Provide transparent rule-based factor breakdown if no ML artifact
        for k in spec.key_features[:5]:
            val = features.get(k)
            factors.append(
                ContributingFactor(
                    feature=k,
                    label=FEATURE_LABELS.get(k, k),
                    value=round(float(val), 2) if val is not None else None,
                    contribution=0.0,
                    direction="neutral",
                    explanation=f"{FEATURE_LABELS.get(k, k)} observed at {val if val is not None else 'missing'}.",
                )
            )

    return RiskAssessmentResponse(
        assessment_id=f"ASM-{uuid.uuid4().hex[:10].upper()}",
        location=LocationOut(**loc),
        disaster_type=disaster_type,
        assessment_mode="hypothetical_simulation" if is_sim else "historical_analysis",
        hazard_support_status=spec.support_status,
        status="assessed",
        risk_index=risk_index,
        risk_category=category,  # type: ignore[arg-type]
        is_hypothetical=is_sim,
        sub_scores=SubScores(
            hazard_weather_score=hazard_weather_score,
            historical_pattern_score=historical_score,
            vulnerability_score=vuln_score,
            exposure_score=exposure_score,
            ml_signal_probability=ml_prob,
        ),
        contributing_factors=factors,
        supporting_evidence={
            "latest_observation": effective_obs,
            "historical_summary": hist_summary,
            "formula_weights": w,
        },
        historical_references=[HistoricalEventOut(**e) for e in hazard_events[:6]],
        anomaly_summary=anomaly_summary,
        data_coverage=coverage,
        missing_information=missing_info,
        model_version=ml_result.get("model_version", "rule-baseline-1.0"),
        explanation_method=ml_result.get("explanation_method", "transparent_rule_weights"),
        source_attribution=list(dict.fromkeys(sources)),
        assessment_timestamp=datetime.now(timezone.utc).isoformat(),
        preparedness_recommendations=_baseline_recommendations(disaster_type, category),
        limitations=limitations,
        disclaimer=RESPONSIBLE_DISCLAIMER,
    )
