"""CSV dataset validation, normalization, outlier analysis, and quality scoring."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

REQUIRED_COLUMNS: dict[str, list[str]] = {
    "locations": [
        "location_id",
        "location_name",
        "district",
        "state",
        "country",
        "latitude",
        "longitude",
        "source",
        "is_synthetic",
    ],
    "historical_events": [
        "event_id",
        "location_id",
        "event_date",
        "event_type",
        "severity",
        "severity_score",
        "duration_days",
        "source",
        "is_synthetic",
        "data_quality",
    ],
    "weather_observations": [
        "observation_id",
        "location_id",
        "observation_date",
        "source",
        "is_synthetic",
        "data_quality",
    ],
}

ALLOWED_EVENT_TYPES = {
    "flood",
    "cyclone",
    "heatwave",
    "landslide",
    "extreme_rainfall",
    "drought",
    "thunderstorm",
    "coastal_flooding",
    "storm_surge",
    "wildfire",
}


@dataclass
class ValidationReport:
    dataset_type: str
    valid: bool
    row_count: int
    duplicate_count: int
    missing_by_column: dict[str, int]
    outliers_detected: list[str]
    errors: list[str]
    warnings: list[str]
    mean_quality_score: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "dataset_type": self.dataset_type,
            "valid": self.valid,
            "row_count": self.row_count,
            "duplicate_count": self.duplicate_count,
            "missing_by_column": self.missing_by_column,
            "outliers_detected": self.outliers_detected,
            "errors": self.errors,
            "warnings": self.warnings,
            "mean_quality_score": self.mean_quality_score,
        }


def validate_dataframe(
    df: pd.DataFrame,
    dataset_type: str,
    known_location_ids: set[str] | None = None,
) -> ValidationReport:
    if dataset_type not in REQUIRED_COLUMNS:
        return ValidationReport(
            dataset_type=dataset_type,
            valid=False,
            row_count=len(df),
            duplicate_count=0,
            missing_by_column={},
            outliers_detected=[],
            errors=[f"Unsupported dataset type: {dataset_type}"],
            warnings=[],
            mean_quality_score=0.0,
        )

    errors: list[str] = []
    warnings: list[str] = []
    outliers: list[str] = []

    req_cols = REQUIRED_COLUMNS[dataset_type]
    missing_cols = [c for c in req_cols if c not in df.columns]
    if missing_cols:
        errors.append(f"Missing required columns: {', '.join(missing_cols)}")
        return ValidationReport(
            dataset_type=dataset_type,
            valid=False,
            row_count=len(df),
            duplicate_count=0,
            missing_by_column={},
            outliers_detected=[],
            errors=errors,
            warnings=warnings,
            mean_quality_score=0.0,
        )

    if len(df) == 0:
        errors.append("Dataset contains zero rows.")

    missing_by_col = {col: int(cnt) for col, cnt in df.isna().sum().items() if cnt > 0}

    pk_col = {
        "locations": "location_id",
        "historical_events": "event_id",
        "weather_observations": "observation_id",
    }[dataset_type]
    dup_count = int(df[pk_col].duplicated().sum())
    if dup_count > 0:
        errors.append(f"Detected {dup_count} duplicate primary key(s) in '{pk_col}'.")

    if dataset_type == "locations":
        lat_ok = pd.to_numeric(df["latitude"], errors="coerce").between(-90, 90).all()
        lon_ok = pd.to_numeric(df["longitude"], errors="coerce").between(-180, 180).all()
        if not lat_ok or not lon_ok:
            errors.append("Invalid WGS84 latitude/longitude coordinates detected.")
        null_infra = sum(missing_by_col.get(c, 0) for c in ("drainage_capacity", "shelter_count", "hospital_count"))
        if null_infra > 0:
            warnings.append(
                f"{null_infra} municipal capacity values are NULL (unverified real-world fields kept null)."
            )

    if dataset_type == "historical_events":
        parsed_dates = pd.to_datetime(df["event_date"], format="%Y-%m-%d", errors="coerce")
        if parsed_dates.isna().any():
            errors.append("Malformed 'event_date' values (expected YYYY-MM-DD).")
        bad_types = set(df["event_type"].dropna().unique()) - ALLOWED_EVENT_TYPES
        if bad_types:
            errors.append(f"Unsupported event_type values: {', '.join(sorted(bad_types))}")
        if known_location_ids is not None:
            orphans = set(df["location_id"].dropna().unique()) - known_location_ids
            if orphans:
                errors.append(f"Foreign key violation: unknown location_id(s) {sorted(orphans)[:5]}")
        sev = pd.to_numeric(df["severity_score"], errors="coerce")
        if ((sev < 0) | (sev > 100)).any():
            errors.append("severity_score must be between 0 and 100.")

    if dataset_type == "weather_observations":
        parsed_dates = pd.to_datetime(df["observation_date"], format="%Y-%m-%d", errors="coerce")
        if parsed_dates.isna().any():
            errors.append("Malformed 'observation_date' values (expected YYYY-MM-DD).")
        if known_location_ids is not None:
            orphans = set(df["location_id"].dropna().unique()) - known_location_ids
            if orphans:
                errors.append(f"Foreign key violation: unknown location_id(s) {sorted(orphans)[:5]}")

        physical_bounds = {
            "rainfall_mm": (0.0, 1100.0),
            "wind_speed_kmh": (0.0, 320.0),
            "temperature_c": (-20.0, 56.0),
            "humidity_percent": (0.0, 100.0),
            "atmospheric_pressure_hpa": (870.0, 1055.0),
        }
        for col, (lo, hi) in physical_bounds.items():
            if col in df.columns:
                vals = pd.to_numeric(df[col], errors="coerce").dropna()
                bad = vals[(vals < lo) | (vals > hi)]
                if len(bad) > 0:
                    outliers.append(f"{col}: {len(bad)} out-of-physical-range values outside [{lo}, {hi}]")

    if "data_quality" in df.columns:
        mean_q = round(float(pd.to_numeric(df["data_quality"], errors="coerce").fillna(0.5).mean()), 4)
    else:
        total_cells = max(len(df) * len(df.columns), 1)
        mean_q = round(1.0 - float(df.isna().sum().sum() / total_cells), 4)

    return ValidationReport(
        dataset_type=dataset_type,
        valid=len(errors) == 0,
        row_count=len(df),
        duplicate_count=dup_count,
        missing_by_column=missing_by_col,
        outliers_detected=outliers,
        errors=errors,
        warnings=warnings,
        mean_quality_score=mean_q,
    )
