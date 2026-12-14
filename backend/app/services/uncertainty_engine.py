"""Uncertainty, missingness, freshness, and coverage assessment engine."""

from __future__ import annotations

from datetime import date
from typing import Any

from app.schemas.risk import DataCoverageReport
from app.services.hazard_config import HAZARD_SPECS

CRITICAL_FEATURES_BY_HAZARD: dict[str, list[str]] = {
    "flood": ["rainfall_mm", "rainfall_3day_mm", "river_water_level_m", "elevation_m", "vulnerability_index"],
    "cyclone": ["wind_speed_kmh", "atmospheric_pressure_hpa", "distance_to_coast_km", "rainfall_mm"],
    "extreme_rainfall": ["rainfall_mm", "rainfall_3day_mm", "humidity_percent"],
    "heatwave": ["temperature_c", "humidity_percent"],
    "landslide": ["rainfall_3day_mm", "soil_moisture", "elevation_m"],
}


def evaluate_data_coverage(
    disaster_type: str,
    location: dict[str, Any],
    latest_obs: dict[str, Any] | None,
    events: list[dict[str, Any]],
    ood_flags: list[str],
    is_simulation: bool = False,
) -> DataCoverageReport:
    missing_fields: list[str] = []

    loc_fields = [
        "elevation_m",
        "distance_to_river_km",
        "distance_to_coast_km",
        "population",
        "drainage_capacity",
        "shelter_count",
        "hospital_count",
        "vulnerability_index",
    ]
    for f in loc_fields:
        if location.get(f) is None:
            missing_fields.append(f"location.{f}")

    obs_fields = [
        "rainfall_mm",
        "rainfall_3day_mm",
        "rainfall_7day_mm",
        "wind_speed_kmh",
        "atmospheric_pressure_hpa",
        "river_water_level_m",
        "soil_moisture",
        "temperature_c",
        "humidity_percent",
    ]
    if latest_obs is None:
        missing_fields.extend([f"weather.{f}" for f in obs_fields])
    else:
        for f in obs_fields:
            if latest_obs.get(f) is None:
                missing_fields.append(f"weather.{f}")

    # Critical hazard fields check
    critical = CRITICAL_FEATURES_BY_HAZARD.get(disaster_type, ["rainfall_mm", "temperature_c"])
    combined_lookup = {**location, **(latest_obs or {})}
    missing_critical = [f for f in critical if combined_lookup.get(f) is None]

    # Calculate coverage score (0 to 1)
    total_tracked = len(loc_fields) + len(obs_fields)
    available_count = total_tracked - len(missing_fields)
    coverage_score = round(max(0.0, min(1.0, available_count / max(total_tracked, 1))), 3)

    real_cnt = sum(1 for e in events if not e.get("is_synthetic", False))
    syn_cnt = sum(1 for e in events if e.get("is_synthetic", False))
    total_ev = len(events)
    syn_prop = round(syn_cnt / total_ev, 3) if total_ev > 0 else 0.0

    # Data freshness check
    freshness_note = "No historical observation timestamp available."
    if latest_obs and latest_obs.get("observation_date"):
        obs_dt = date.fromisoformat(str(latest_obs["observation_date"]))
        age_days = (date.today() - obs_dt).days
        if age_days <= 7:
            freshness_note = f"Latest observation dated {obs_dt.isoformat()} ({age_days}d old)."
        else:
            freshness_note = (
                f"Historical dataset snapshot dated {obs_dt.isoformat()} ({age_days}d old). "
                "Check live Open-Meteo/NDMA feeds for today's conditions."
            )

    spec = HAZARD_SPECS.get(disaster_type)
    model_app = (
        f"{spec.support_status.replace('_', ' ').title()} for {spec.display_name}"
        if spec
        else "Unsupported hazard type"
    )
    if spec and spec.support_status == "unavailable":
        model_app = "Unavailable: insufficient hazard-specific observations for ML scoring; preparedness guidance only."

    # Determine coverage status
    if spec and spec.support_status == "unavailable":
        status = "insufficient_data"
    elif (not is_simulation and (latest_obs is None or len(missing_critical) >= max(2, len(critical) // 2 + 1) or coverage_score < 0.42)):
        status = "insufficient_data"
    elif len(missing_critical) > 0 or coverage_score < 0.78 or len(ood_flags) > 0:
        status = "partial_coverage"
    else:
        status = "sufficient"

    return DataCoverageReport(
        status=status,
        coverage_score=coverage_score,
        missing_fields=missing_fields,
        freshness_note=freshness_note,
        historical_sample_size=total_ev,
        real_events_count=real_cnt,
        synthetic_events_count=syn_cnt,
        synthetic_data_proportion=syn_prop,
        out_of_distribution_flags=ood_flags,
        model_applicability=model_app,
    )
