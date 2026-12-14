"""Historical pattern analysis, anomaly detection, and multi-feature similarity search."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd


def compute_historical_summary(
    events: list[dict[str, Any]],
    disaster_type: str | None = None,
) -> dict[str, Any]:
    filtered = [e for e in events if not disaster_type or e["event_type"] == disaster_type]
    if not filtered:
        return {
            "total_events": 0,
            "real_events": 0,
            "synthetic_events": 0,
            "mean_severity_score": None,
            "peak_months": [],
            "severity_distribution": {},
            "yearly_counts": [],
            "trend_note": "No historical events matched the selected filters.",
        }

    df = pd.DataFrame(filtered)
    df["year"] = df["event_date"].str.slice(0, 4).astype(int)
    df["month"] = df["event_date"].str.slice(5, 7).astype(int)

    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    monthly = df["month"].value_counts().sort_index()
    peak_months = [
        {"month": month_names[m - 1], "month_num": int(m), "count": int(c)}
        for m, c in monthly.items()
    ]
    peak_months_sorted = sorted(peak_months, key=lambda x: x["count"], reverse=True)[:3]

    yearly = (
        df.groupby(["year", "is_synthetic"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
        .sort_values("year")
    )
    yearly_counts = []
    for _, row in yearly.iterrows():
        real_c = int(row.get(False, 0))
        syn_c = int(row.get(True, 0))
        yearly_counts.append(
            {"year": int(row["year"]), "real": real_c, "synthetic": syn_c, "total": real_c + syn_c}
        )

    # Simple linear trend over yearly total counts (explicitly described as descriptive, not causal)
    trend_note = "Insufficient multi-year span for trend estimation."
    if len(yearly_counts) >= 4:
        yrs = np.array([y["year"] for y in yearly_counts], dtype=float)
        cnts = np.array([y["total"] for y in yearly_counts], dtype=float)
        slope = float(np.polyfit(yrs, cnts, 1)[0])
        direction = "upward" if slope > 0.08 else ("downward" if slope < -0.08 else "stable")
        trend_note = (
            f"Recorded event frequency shows a {direction} descriptive slope ({slope:+.2f} events/year); "
            "observation density and reporting coverage may contribute alongside climate variability (correlation is not causation)."
        )

    return {
        "total_events": int(len(df)),
        "real_events": int((~df["is_synthetic"]).sum()),
        "synthetic_events": int(df["is_synthetic"].sum()),
        "mean_severity_score": round(float(df["severity_score"].mean()), 1),
        "peak_months": peak_months_sorted,
        "monthly_distribution": peak_months,
        "severity_distribution": {k: int(v) for k, v in df["severity"].value_counts().items()},
        "yearly_counts": yearly_counts,
        "trend_note": trend_note,
    }


def detect_environmental_anomalies(
    latest_obs: dict[str, Any] | None,
    location_observations: list[dict[str, Any]],
) -> dict[str, Any]:
    """Detect statistical meteorological anomalies via robust z-score against local baseline."""
    if not latest_obs or len(location_observations) < 10:
        return {
            "status": "insufficient_baseline",
            "anomalies": [],
            "method": "Z-score vs. location historical seasonal baseline (requires >= 10 observations).",
        }

    df = pd.DataFrame(location_observations)
    checked = [
        ("rainfall_mm", "24h Rainfall (mm)"),
        ("rainfall_3day_mm", "3-Day Rainfall (mm)"),
        ("wind_speed_kmh", "Sustained Wind (km/h)"),
        ("temperature_c", "Temperature (°C)"),
        ("atmospheric_pressure_hpa", "Pressure (hPa)"),
        ("river_water_level_m", "River Level (m)"),
    ]
    anomalies: list[dict[str, Any]] = []
    for col, label in checked:
        val = latest_obs.get(col)
        if val is None:
            continue
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        if len(series) < 8:
            continue
        mean_v = float(series.mean())
        std_v = float(series.std())
        if std_v < 1e-6:
            continue
        z = (float(val) - mean_v) / std_v
        if abs(z) >= 2.0:
            anomalies.append(
                {
                    "metric": col,
                    "label": label,
                    "observed": round(float(val), 2),
                    "baseline_mean": round(mean_v, 2),
                    "baseline_std": round(std_v, 2),
                    "z_score": round(z, 2),
                    "severity": "extreme_anomaly" if abs(z) >= 3.0 else "moderate_anomaly",
                }
            )

    return {
        "status": "anomalies_detected" if anomalies else "within_normal_range",
        "anomalies": anomalies,
        "baseline_sample_size": len(df),
        "method": "Standardized Z-score (|z| >= 2.0) relative to local multi-year observation baseline. Statistical anomaly indicates unusual conditions, not an official disaster alert.",
    }


def find_similar_historical_events(
    target_features: dict[str, float | None],
    disaster_type: str,
    events_with_obs: list[dict[str, Any]],
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Find historically similar disasters by normalized environmental & geographic vector distance."""
    compare_cols = [
        ("rainfall_3day_mm", 350.0),
        ("wind_speed_kmh", 160.0),
        ("atmospheric_pressure_hpa", 60.0),
        ("river_water_level_m", 10.0),
        ("soil_moisture", 1.0),
        ("temperature_c", 25.0),
        ("distance_to_coast_km", 200.0),
    ]

    candidates = [e for e in events_with_obs if e["event_type"] == disaster_type]
    if not candidates:
        candidates = events_with_obs

    scored: list[dict[str, Any]] = []
    for ev in candidates:
        sq_dists: list[float] = []
        matched_dims: list[str] = []
        for col, scale in compare_cols:
            v1 = target_features.get(col)
            v2 = ev.get(col)
            if v1 is None or v2 is None:
                continue
            if isinstance(v1, float) and math.isnan(v1):
                continue
            if isinstance(v2, float) and math.isnan(v2):
                continue
            diff = (float(v1) - float(v2)) / scale
            sq_dists.append(diff * diff)
            if abs(diff) < 0.25:
                matched_dims.append(col)

        if not sq_dists:
            continue
        rmse = math.sqrt(sum(sq_dists) / len(sq_dists))
        similarity = round(max(0.0, min(1.0, math.exp(-2.2 * rmse))), 3)
        scored.append(
            {
                "event_id": ev["event_id"],
                "location_id": ev["location_id"],
                "location_name": ev.get("location_name", ev["location_id"]),
                "state": ev.get("state", ""),
                "event_date": ev["event_date"],
                "event_type": ev["event_type"],
                "severity": ev["severity"],
                "severity_score": ev["severity_score"],
                "is_synthetic": ev["is_synthetic"],
                "source": ev["source"],
                "similarity_score": similarity,
                "matching_features": matched_dims,
            }
        )

    scored.sort(key=lambda x: (x["similarity_score"], not x["is_synthetic"]), reverse=True)
    return scored[:limit]
