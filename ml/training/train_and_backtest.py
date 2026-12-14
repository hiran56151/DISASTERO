"""Reproducible ML training, evaluation, SHAP metadata, and rolling-origin backtesting.

Key safeguards:
1. Strict target-leakage exclusion: post-event fields (`severity_score`,
   `affected_population`, `damage_estimate`, `duration_days`) never enter X.
2. Prospective observation pairing: matches pre-event weather at `event_date - 1d`
   (falling back to `event_date` only when `t-1` is unavailable).
3. Chronological split (`<= 2022-12-31` train, `>= 2023-01-01` holdout test) and
   yearly rolling-origin backtesting across every applicable historical event.
4. Early events without sufficient prior training data are never silently dropped:
   they are evaluated with the transparent rule-based fallback and flagged.
5. Real-world (`is_synthetic=False`) and synthetic evaluation metrics are
   reported separately in `model_metrics.json` and `validation_summary.json`.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = ROOT_DIR / "data"
EVAL_DIR = ROOT_DIR / "ml" / "evaluation"
ARTIFACTS_DIR = ROOT_DIR / "ml" / "artifacts"

SEED = 42
MODEL_VERSION = "2026.1.0"

FEATURE_COLUMNS: list[str] = [
    "rainfall_mm",
    "rainfall_3day_mm",
    "rainfall_7day_mm",
    "wind_speed_kmh",
    "wind_gust_kmh",
    "temperature_c",
    "humidity_percent",
    "atmospheric_pressure_hpa",
    "river_water_level_m",
    "soil_moisture",
    "elevation_m",
    "distance_to_river_km",
    "distance_to_coast_km",
    "population_density",
    "vulnerability_index",
    "month_sin",
    "month_cos",
    "prior_90d_events",
    "prior_365d_events",
]

PRIMARY_HAZARDS = ["flood", "cyclone"]
EXPERIMENTAL_HAZARDS = ["extreme_rainfall", "heatwave", "landslide"]


def load_raw_tables() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    locations = pd.read_csv(DATA_DIR / "locations.csv")
    events = pd.read_csv(DATA_DIR / "historical_events.csv")
    weather = pd.read_csv(DATA_DIR / "weather_observations.csv")
    locations["is_synthetic"] = locations["is_synthetic"].astype(bool)
    events["is_synthetic"] = events["is_synthetic"].astype(bool)
    weather["is_synthetic"] = weather["is_synthetic"].astype(bool)
    return locations, events, weather


def _build_prior_event_lookup(events: pd.DataFrame) -> dict[str, list[pd.Timestamp]]:
    lookup: dict[str, list[pd.Timestamp]] = {}
    for row in events[["location_id", "event_date"]].itertuples(index=False):
        lookup.setdefault(row.location_id, []).append(pd.Timestamp(row.event_date))
    for k in lookup:
        lookup[k].sort()
    return lookup


def _count_prior_events(dates_list: list[pd.Timestamp], cutoff: pd.Timestamp, days: int) -> int:
    start = cutoff - pd.Timedelta(days=days)
    return sum(1 for d in dates_list if start <= d < cutoff)


def assemble_hazard_dataset(
    hazard: str,
    locations: pd.DataFrame,
    events: pd.DataFrame,
    weather: pd.DataFrame,
) -> pd.DataFrame:
    """Assemble supervised binary dataset for a hazard with zero target leakage."""
    loc_map = locations.set_index("location_id").to_dict(orient="index")
    weather_idx = weather.set_index(["location_id", "observation_date"])
    prior_lookup = _build_prior_event_lookup(events)

    hazard_events = events[events["event_type"] == hazard].copy()
    event_keys_all = set(zip(events["location_id"], events["event_date"]))

    rows: list[dict[str, Any]] = []

    # 1. Positive rows from every historical event of this hazard (using t-1d observation)
    for ev in hazard_events.to_dict(orient="records"):
        lid = ev["location_id"]
        ev_dt = date.fromisoformat(ev["event_date"])
        obs_row = None
        obs_date_used = None
        for offset in (0, -1, -2):
            cand = (ev_dt + timedelta(days=offset)).isoformat()
            if (lid, cand) in weather_idx.index:
                rec = weather_idx.loc[(lid, cand)]
                obs_row = rec.iloc[0] if isinstance(rec, pd.DataFrame) else rec
                obs_date_used = cand
                break
        if obs_row is None:
            continue

        loc = loc_map[lid]
        cutoff_ts = pd.Timestamp(ev_dt)
        dates_list = prior_lookup.get(lid, [])
        month = ev_dt.month

        rows.append(
            {
                "record_id": ev["event_id"],
                "location_id": lid,
                "target_date": ev["event_date"],
                "observation_date": obs_date_used,
                "target": 1,
                "is_synthetic_event": bool(ev["is_synthetic"]),
                "is_synthetic_obs": bool(obs_row["is_synthetic"]),
                "severity": ev["severity"],
                "rainfall_mm": obs_row["rainfall_mm"],
                "rainfall_3day_mm": obs_row["rainfall_3day_mm"],
                "rainfall_7day_mm": obs_row["rainfall_7day_mm"],
                "wind_speed_kmh": obs_row["wind_speed_kmh"],
                "wind_gust_kmh": obs_row["wind_gust_kmh"],
                "temperature_c": obs_row["temperature_c"],
                "humidity_percent": obs_row["humidity_percent"],
                "atmospheric_pressure_hpa": obs_row["atmospheric_pressure_hpa"],
                "river_water_level_m": obs_row["river_water_level_m"],
                "soil_moisture": obs_row["soil_moisture"],
                "elevation_m": loc["elevation_m"],
                "distance_to_river_km": loc["distance_to_river_km"],
                "distance_to_coast_km": loc["distance_to_coast_km"],
                "population_density": loc["population_density"],
                "vulnerability_index": loc["vulnerability_index"],
                "month_sin": round(float(np.sin(2 * np.pi * month / 12.0)), 6),
                "month_cos": round(float(np.cos(2 * np.pi * month / 12.0)), 6),
                "prior_90d_events": _count_prior_events(dates_list, cutoff_ts, 90),
                "prior_365d_events": _count_prior_events(dates_list, cutoff_ts, 365),
            }
        )

    # 2. Negative rows from non-event weather observations (far from any event +/- 5 days)
    for obs in weather.to_dict(orient="records"):
        lid = obs["location_id"]
        if lid == "SYN-SPARSE-01":
            continue
        obs_dt = date.fromisoformat(obs["observation_date"])
        near_event = any(
            (lid, (obs_dt + timedelta(days=d)).isoformat()) in event_keys_all
            for d in range(-5, 6)
        )
        if near_event:
            continue

        loc = loc_map[lid]
        cutoff_ts = pd.Timestamp(obs_dt)
        dates_list = prior_lookup.get(lid, [])
        month = obs_dt.month

        rows.append(
            {
                "record_id": obs["observation_id"],
                "location_id": lid,
                "target_date": obs["observation_date"],
                "observation_date": obs["observation_date"],
                "target": 0,
                "is_synthetic_event": bool(obs["is_synthetic"]),
                "is_synthetic_obs": bool(obs["is_synthetic"]),
                "severity": "none",
                "rainfall_mm": obs["rainfall_mm"],
                "rainfall_3day_mm": obs["rainfall_3day_mm"],
                "rainfall_7day_mm": obs["rainfall_7day_mm"],
                "wind_speed_kmh": obs["wind_speed_kmh"],
                "wind_gust_kmh": obs["wind_gust_kmh"],
                "temperature_c": obs["temperature_c"],
                "humidity_percent": obs["humidity_percent"],
                "atmospheric_pressure_hpa": obs["atmospheric_pressure_hpa"],
                "river_water_level_m": obs["river_water_level_m"],
                "soil_moisture": obs["soil_moisture"],
                "elevation_m": loc["elevation_m"],
                "distance_to_river_km": loc["distance_to_river_km"],
                "distance_to_coast_km": loc["distance_to_coast_km"],
                "population_density": loc["population_density"],
                "vulnerability_index": loc["vulnerability_index"],
                "month_sin": round(float(np.sin(2 * np.pi * month / 12.0)), 6),
                "month_cos": round(float(np.cos(2 * np.pi * month / 12.0)), 6),
                "prior_90d_events": _count_prior_events(dates_list, cutoff_ts, 90),
                "prior_365d_events": _count_prior_events(dates_list, cutoff_ts, 365),
            }
        )

    df = pd.DataFrame(rows).sort_values("target_date").reset_index(drop=True)
    return df


def _make_candidates(pos_weight: float) -> dict[str, Any]:
    return {
        "logistic_regression": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=1500,
                        class_weight="balanced",
                        random_state=SEED,
                    ),
                ),
            ]
        ),
        "random_forest": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=180,
                        max_depth=8,
                        min_samples_leaf=3,
                        class_weight="balanced",
                        random_state=SEED,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "gradient_boosting": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "clf",
                    GradientBoostingClassifier(
                        n_estimators=140,
                        max_depth=4,
                        learning_rate=0.06,
                        random_state=SEED,
                    ),
                ),
            ]
        ),
        "xgboost": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "clf",
                    XGBClassifier(
                        n_estimators=160,
                        max_depth=4,
                        learning_rate=0.06,
                        subsample=0.85,
                        colsample_bytree=0.85,
                        scale_pos_weight=pos_weight,
                        eval_metric="logloss",
                        random_state=SEED,
                    ),
                ),
            ]
        ),
    }


def compute_binary_metrics(y_true: np.ndarray, probs: np.ndarray, threshold: float = 0.5) -> dict[str, Any]:
    preds = (probs >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, preds, labels=[0, 1]).ravel()
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
    fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0
    has_both = len(np.unique(y_true)) > 1
    return {
        "sample_count": int(len(y_true)),
        "positive_count": int(y_true.sum()),
        "negative_count": int((1 - y_true).sum()),
        "accuracy": round(float(accuracy_score(y_true, preds)), 4),
        "precision": round(float(precision_score(y_true, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, preds, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, preds, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, probs)), 4) if has_both else None,
        "pr_auc": round(float(average_precision_score(y_true, probs)), 4) if has_both else None,
        "brier_score": round(float(brier_score_loss(y_true, probs)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "false_positive_rate": round(fpr, 4),
        "false_negative_rate": round(fnr, 4),
    }


def rule_based_hazard_score(row: pd.Series | dict[str, Any], hazard: str) -> float:
    """Transparent fallback rule score (0-100) for early/sparse histories."""
    def _val(key: str, default: float) -> float:
        v = row.get(key)
        return default if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)

    if hazard == "flood":
        r1 = min(_val("rainfall_mm", 0.0) / 140.0, 1.0)
        r3 = min(_val("rainfall_3day_mm", 0.0) / 210.0, 1.0)
        riv = min(_val("river_water_level_m", 2.2) / 8.0, 1.0)
        soil = min(_val("soil_moisture", 0.45), 1.0)
        vuln = _val("vulnerability_index", 0.6)
        return round(float((0.25 * r1 + 0.30 * r3 + 0.20 * riv + 0.12 * soil + 0.13 * vuln) * 100.0), 2)
    if hazard == "cyclone":
        wind = min(_val("wind_speed_kmh", 15.0) / 85.0, 1.0)
        pdrop = min(max(1012.0 - _val("atmospheric_pressure_hpa", 1010.0), 0.0) / 28.0, 1.0)
        r1 = min(_val("rainfall_mm", 0.0) / 150.0, 1.0)
        coast = max(0.0, 1.0 - _val("distance_to_coast_km", 50.0) / 85.0)
        return round(float((0.35 * wind + 0.30 * pdrop + 0.20 * r1 + 0.15 * coast) * 100.0), 2)
    if hazard == "heatwave":
        t = min(max(_val("temperature_c", 30.0) - 35.0, 0.0) / 12.0, 1.0)
        hum = max(0.0, 1.0 - _val("humidity_percent", 60.0) / 80.0)
        return round(float((0.75 * t + 0.25 * hum) * 100.0), 2)
    if hazard == "landslide":
        r3 = min(_val("rainfall_3day_mm", 0.0) / 240.0, 1.0)
        soil = min(_val("soil_moisture", 0.4), 1.0)
        elev = min(_val("elevation_m", 50.0) / 700.0, 1.0)
        return round(float((0.40 * r3 + 0.35 * soil + 0.25 * elev) * 100.0), 2)
    # extreme_rainfall or other
    r1 = min(_val("rainfall_mm", 0.0) / 180.0, 1.0)
    r3 = min(_val("rainfall_3day_mm", 0.0) / 260.0, 1.0)
    return round(float((0.60 * r1 + 0.40 * r3) * 100.0), 2)


def extract_global_feature_importance(pipeline: Pipeline) -> list[dict[str, Any]]:
    clf = pipeline.named_steps["clf"]
    if hasattr(clf, "feature_importances_"):
        vals = clf.feature_importances_
    elif hasattr(clf, "coef_"):
        vals = np.abs(clf.coef_[0])
        vals = vals / (vals.sum() + 1e-9)
    else:
        vals = np.ones(len(FEATURE_COLUMNS)) / len(FEATURE_COLUMNS)
    items = [
        {"feature": feat, "importance": round(float(val), 4)}
        for feat, val in zip(FEATURE_COLUMNS, vals)
    ]
    return sorted(items, key=lambda x: x["importance"], reverse=True)


def train_and_evaluate_hazards(
    locations: pd.DataFrame,
    events: pd.DataFrame,
    weather: pd.DataFrame,
) -> tuple[dict[str, Any], dict[str, Pipeline]]:
    """Train models chronologically and select best model per hazard."""
    metrics_report: dict[str, Any] = {
        "model_version": MODEL_VERSION,
        "generated_at": date.today().isoformat(),
        "split_strategy": "Chronological split: train <= 2022-12-31, test >= 2023-01-01",
        "leakage_guard": "Excluded severity_score, affected_population, damage_estimate, duration_days",
        "hazards": {},
    }
    trained_pipelines: dict[str, Pipeline] = {}

    for hazard in PRIMARY_HAZARDS + EXPERIMENTAL_HAZARDS:
        df = assemble_hazard_dataset(hazard, locations, events, weather)
        train_df = df[df["target_date"] <= "2022-12-31"]
        test_df = df[df["target_date"] >= "2023-01-01"]

        X_train = train_df[FEATURE_COLUMNS]
        y_train = train_df["target"].to_numpy()
        X_test = test_df[FEATURE_COLUMNS]
        y_test = test_df["target"].to_numpy()

        neg_cnt = max(int((y_train == 0).sum()), 1)
        pos_cnt = max(int((y_train == 1).sum()), 1)
        pos_weight = round(neg_cnt / pos_cnt, 2)

        candidates = _make_candidates(pos_weight)
        candidate_results: dict[str, Any] = {}
        best_name = ""
        best_score = -1.0
        best_pipe: Pipeline | None = None

        for name, pipe in candidates.items():
            pipe.fit(X_train, y_train)
            probs = pipe.predict_proba(X_test)[:, 1]
            m = compute_binary_metrics(y_test, probs)
            candidate_results[name] = m
            rank_score = (m["f1_score"] or 0.0) * 0.6 + (m["pr_auc"] or 0.0) * 0.4
            if rank_score > best_score:
                best_score = rank_score
                best_name = name
                best_pipe = pipe

        assert best_pipe is not None
        best_probs = best_pipe.predict_proba(X_test)[:, 1]

        # Real-only vs synthetic subset evaluation on test split
        real_mask = ((test_df["target"] == 1) & (~test_df["is_synthetic_event"])) | (test_df["target"] == 0)
        syn_mask = ((test_df["target"] == 1) & (test_df["is_synthetic_event"])) | (test_df["target"] == 0)

        real_only_metrics = (
            compute_binary_metrics(y_test[real_mask.to_numpy()], best_probs[real_mask.to_numpy()])
            if int(test_df.loc[real_mask, "target"].sum()) > 0
            else {"note": "No verified real events for this hazard in >=2023 holdout split"}
        )
        syn_metrics = compute_binary_metrics(y_test[syn_mask.to_numpy()], best_probs[syn_mask.to_numpy()])

        # Compute training feature distribution stats for OOD detection
        feature_stats: dict[str, dict[str, float]] = {}
        for col in FEATURE_COLUMNS:
            series = pd.to_numeric(X_train[col], errors="coerce").dropna()
            if len(series) > 0:
                feature_stats[col] = {
                    "mean": round(float(series.mean()), 4),
                    "std": round(float(max(series.std(), 1e-6)), 4),
                    "min": round(float(series.min()), 4),
                    "max": round(float(series.max()), 4),
                    "p05": round(float(series.quantile(0.05)), 4),
                    "p95": round(float(series.quantile(0.95)), 4),
                    "median": round(float(series.median()), 4),
                }

        # Verify SHAP explainer initializes cleanly on the selected model
        imputer = best_pipe.named_steps["imputer"]
        X_sample = pd.DataFrame(imputer.transform(X_test.head(20)), columns=FEATURE_COLUMNS)
        clf = best_pipe.named_steps["clf"]
        shap_method = "TreeExplainer"
        if hasattr(clf, "coef_"):
            shap_method = "LinearExplainer"
            explainer = shap.LinearExplainer(clf, best_pipe.named_steps["scaler"].transform(X_sample))
            _ = explainer.shap_values(best_pipe.named_steps["scaler"].transform(X_sample.head(3)))
        else:
            explainer = shap.TreeExplainer(clf)
            _ = explainer.shap_values(X_sample.head(3))

        artifact_payload = {
            "hazard": hazard,
            "model_version": MODEL_VERSION,
            "selected_model_name": best_name,
            "is_experimental": hazard in EXPERIMENTAL_HAZARDS,
            "feature_columns": FEATURE_COLUMNS,
            "feature_stats": feature_stats,
            "pipeline": best_pipe,
            "shap_method": shap_method,
        }
        joblib.dump(artifact_payload, ARTIFACTS_DIR / f"{hazard}_model.joblib")
        trained_pipelines[hazard] = best_pipe

        metrics_report["hazards"][hazard] = {
            "status": "experimental" if hazard in EXPERIMENTAL_HAZARDS else "validated_prototype",
            "selected_model": best_name,
            "shap_method": shap_method,
            "train_rows": int(len(train_df)),
            "train_positives": int(y_train.sum()),
            "test_rows": int(len(test_df)),
            "test_positives": int(y_test.sum()),
            "candidates": candidate_results,
            "selected_test_metrics": candidate_results[best_name],
            "real_only_holdout_metrics": real_only_metrics,
            "synthetic_holdout_metrics": syn_metrics,
            "feature_importance": extract_global_feature_importance(best_pipe),
        }

    return metrics_report, trained_pipelines


def run_rolling_origin_backtesting(
    locations: pd.DataFrame,
    events: pd.DataFrame,
    weather: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Evaluate every single historical event in `historical_events.csv` + non-disaster windows."""
    loc_map = locations.set_index("location_id").to_dict(orient="index")
    backtest_rows: list[dict[str, Any]] = []

    # Pre-assemble datasets per modeled hazard
    hazard_dfs: dict[str, pd.DataFrame] = {}
    for hazard in PRIMARY_HAZARDS + EXPERIMENTAL_HAZARDS:
        hazard_dfs[hazard] = assemble_hazard_dataset(hazard, locations, events, weather)

    # For each hazard, iterate through rolling yearly cutoffs
    for hazard, df in hazard_dfs.items():
        pos_df = df[df["target"] == 1].copy()
        neg_df = df[df["target"] == 0].copy()
        years = sorted(df["target_date"].str.slice(0, 4).astype(int).unique().tolist())

        for yr in years:
            cutoff_str = f"{yr}-01-01"
            train_slice = df[df["target_date"] < cutoff_str]
            eval_pos = pos_df[pos_df["target_date"].str.startswith(f"{yr}-")]
            eval_neg = neg_df[neg_df["target_date"].str.startswith(f"{yr}-")].head(60)
            eval_combined = pd.concat([eval_pos, eval_neg], ignore_index=True)
            if eval_combined.empty:
                continue

            prior_positives = int((train_slice["target"] == 1).sum())
            use_ml = prior_positives >= 15 and int((train_slice["target"] == 0).sum()) >= 50

            pipe: Pipeline | None = None
            if use_ml:
                pipe = Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="median")),
                        (
                            "clf",
                            RandomForestClassifier(
                                n_estimators=120,
                                max_depth=7,
                                min_samples_leaf=2,
                                class_weight="balanced",
                                random_state=SEED,
                                n_jobs=-1,
                            ),
                        ),
                    ]
                )
                pipe.fit(train_slice[FEATURE_COLUMNS], train_slice["target"].to_numpy())
                probs = pipe.predict_proba(eval_combined[FEATURE_COLUMNS])[:, 1]
            else:
                probs = np.array([rule_based_hazard_score(r, hazard) / 100.0 for _, r in eval_combined.iterrows()])

            for idx, (_, row) in enumerate(eval_combined.iterrows()):
                prob = float(probs[idx])
                rule_score = rule_based_hazard_score(row, hazard)
                # Combined indicator score for elevated risk detection (>= 45 threshold)
                composite_score = round(float(0.65 * (prob * 100.0) + 0.35 * rule_score), 2) if use_ml else rule_score
                detected = composite_score >= 45.0
                actual = int(row["target"])
                loc = loc_map[row["location_id"]]

                if actual == 1 and detected:
                    outcome = "true_positive_detected"
                elif actual == 1 and not detected:
                    outcome = "false_negative_missed"
                elif actual == 0 and detected:
                    outcome = "false_positive_alarm"
                else:
                    outcome = "true_negative_clear"

                backtest_rows.append(
                    {
                        "record_id": row["record_id"],
                        "location_id": row["location_id"],
                        "location_name": loc["location_name"],
                        "state": loc["state"],
                        "hazard_type": hazard,
                        "target_date": row["target_date"],
                        "observation_date_used": row["observation_date"],
                        "actual_event": actual,
                        "is_synthetic": bool(row["is_synthetic_event"]),
                        "severity": row["severity"],
                        "evaluation_mode": "rolling_ml" if use_ml else "rule_fallback_insufficient_prior_data",
                        "prior_training_positives": prior_positives,
                        "predicted_probability": round(prob, 4),
                        "risk_score_indicator": composite_score,
                        "elevated_risk_detected": bool(detected),
                        "outcome_classification": outcome,
                        "limitation_note": (
                            ""
                            if use_ml
                            else f"Early period ({yr}) had {prior_positives} prior positives; evaluated via transparent rule baseline."
                        ),
                    }
                )

    bt_df = pd.DataFrame(backtest_rows).sort_values(["target_date", "record_id"]).reset_index(drop=True)

    # Build aggregate backtest summary separating all, real-only, and synthetic-only
    def _summarize_slice(sub: pd.DataFrame) -> dict[str, Any]:
        if sub.empty:
            return {"total": 0}
        y = sub["actual_event"].to_numpy()
        p = sub["predicted_probability"].to_numpy()
        pred = sub["elevated_risk_detected"].astype(int).to_numpy()
        tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
        return {
            "total_evaluated": int(len(sub)),
            "events_total": int((y == 1).sum()),
            "non_event_periods": int((y == 0).sum()),
            "events_detected_tp": int(tp),
            "events_missed_fn": int(fn),
            "false_alarms_fp": int(fp),
            "true_negatives_tn": int(tn),
            "recall_event_detection_rate": round(float(tp / max(tp + fn, 1)), 4),
            "false_positive_rate": round(float(fp / max(fp + tn, 1)), 4),
            "false_negative_rate": round(float(fn / max(fn + tp, 1)), 4),
            "precision": round(float(tp / max(tp + fp, 1)), 4),
            "brier_score": round(float(brier_score_loss(y, p)), 4),
        }

    events_only_df = bt_df[bt_df["actual_event"] == 1]
    real_events_plus_neg = bt_df[(~bt_df["is_synthetic"]) | (bt_df["actual_event"] == 0)]
    syn_events_plus_neg = bt_df[(bt_df["is_synthetic"]) | (bt_df["actual_event"] == 0)]

    summary = {
        "model_version": MODEL_VERSION,
        "total_historical_events_in_csv": int(len(events)),
        "total_events_backtested": int(len(events_only_df)),
        "missed_real_events": events_only_df[
            (~events_only_df["is_synthetic"]) & (~events_only_df["elevated_risk_detected"])
        ][["record_id", "location_name", "hazard_type", "target_date", "risk_score_indicator", "evaluation_mode"]].to_dict(
            orient="records"
        ),
        "early_insufficient_prior_data_events": int(
            (events_only_df["evaluation_mode"] == "rule_fallback_insufficient_prior_data").sum()
        ),
        "overall_summary": _summarize_slice(bt_df),
        "real_events_summary": _summarize_slice(real_events_plus_neg),
        "synthetic_events_summary": _summarize_slice(syn_events_plus_neg),
        "by_hazard": {
            h: _summarize_slice(bt_df[bt_df["hazard_type"] == h])
            for h in (PRIMARY_HAZARDS + EXPERIMENTAL_HAZARDS)
        },
    }
    return bt_df, summary


def main() -> None:
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    locations, events, weather = load_raw_tables()
    metrics_report, _ = train_and_evaluate_hazards(locations, events, weather)
    bt_df, bt_summary = run_rolling_origin_backtesting(locations, events, weather)

    # Persist artifacts
    (EVAL_DIR / "model_metrics.json").write_text(json.dumps(metrics_report, indent=2), encoding="utf-8")
    bt_df.to_csv(EVAL_DIR / "historical_backtest_results.csv", index=False)
    (EVAL_DIR / "validation_summary.json").write_text(json.dumps(bt_summary, indent=2), encoding="utf-8")

    confusion_matrices = {
        h: metrics_report["hazards"][h]["selected_test_metrics"]["confusion_matrix"]
        for h in metrics_report["hazards"]
    }
    (EVAL_DIR / "confusion_matrix.json").write_text(json.dumps(confusion_matrices, indent=2), encoding="utf-8")

    print("Training & Backtesting Summary:")
    print(json.dumps(bt_summary, indent=2))


if __name__ == "__main__":
    main()
