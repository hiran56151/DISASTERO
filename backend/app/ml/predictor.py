"""ML model artifact loader, SHAP explainability engine, and OOD detector."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import shap

from app.core.config import get_settings
from app.services.hazard_config import FEATURE_LABELS, HAZARD_SPECS


class ModelRegistry:
    def __init__(self) -> None:
        self._cache: dict[str, dict[str, Any]] = {}

    def reload(self) -> None:
        self._cache.clear()

    def get_artifact(self, hazard: str) -> dict[str, Any] | None:
        if hazard in self._cache:
            return self._cache[hazard]
        settings = get_settings()
        path = settings.ML_DIR / "artifacts" / f"{hazard}_model.joblib"
        if not path.exists():
            return None
        payload = joblib.load(path)
        self._cache[hazard] = payload
        return payload

    def predict_and_explain(
        self,
        hazard: str,
        features: dict[str, float | None],
    ) -> dict[str, Any]:
        artifact = self.get_artifact(hazard)
        if artifact is None:
            return {
                "available": False,
                "model_version": "rule-baseline-1.0",
                "selected_model": "rule_based_fallback",
                "probability": None,
                "ood_flags": [],
                "shap_factors": [],
                "explanation_method": "transparent_rule_weights",
            }

        feature_cols: list[str] = artifact["feature_columns"]
        pipe = artifact["pipeline"]
        stats: dict[str, dict[str, float]] = artifact.get("feature_stats", {})

        row_df = pd.DataFrame([{col: features.get(col) for col in feature_cols}])
        prob = float(pipe.predict_proba(row_df)[0, 1])

        # Out-of-distribution checks against training distribution
        ood_flags: list[str] = []
        for col in feature_cols:
            val = features.get(col)
            if val is None or col not in stats:
                continue
            st = stats[col]
            z = abs(float(val) - st["mean"]) / max(st["std"], 1e-6)
            if z > 3.5 or float(val) > st["max"] * 1.25 or float(val) < st["min"] - abs(st["std"] * 2.0):
                label = FEATURE_LABELS.get(col, col)
                ood_flags.append(
                    f"{label} ({val}) lies outside historical training range [{st['min']}, {st['max']}]."
                )

        # Compute instance-level SHAP contributions
        shap_factors: list[dict[str, Any]] = []
        explanation_method = f"SHAP ({artifact.get('shap_method', 'TreeExplainer')})"
        try:
            imputer = pipe.named_steps["imputer"]
            clf = pipe.named_steps["clf"]
            x_imp = pd.DataFrame(imputer.transform(row_df), columns=feature_cols)

            if "scaler" in pipe.named_steps:
                x_scaled = pipe.named_steps["scaler"].transform(x_imp)
                # Use zero background in standardized space as neutral mean reference
                explainer = shap.LinearExplainer(clf, np.zeros((1, len(feature_cols))))
                vals = explainer.shap_values(x_scaled)
            else:
                explainer = shap.TreeExplainer(clf)
                vals = explainer.shap_values(x_imp)

            arr = np.asarray(vals)
            if arr.ndim == 3:
                # Binary classifier with shape (1, n_features, 2)
                contribs = arr[0, :, 1]
            elif arr.ndim == 2:
                contribs = arr[0, :]
            else:
                contribs = arr.flatten()

            pairs = list(zip(feature_cols, contribs))
            pairs.sort(key=lambda item: abs(float(item[1])), reverse=True)
            for feat, c in pairs[:8]:
                c_val = round(float(c), 4)
                raw_val = features.get(feat)
                label = FEATURE_LABELS.get(feat, feat)
                direction = (
                    "increases_risk" if c_val > 0.005 else ("decreases_risk" if c_val < -0.005 else "neutral")
                )
                shap_factors.append(
                    {
                        "feature": feat,
                        "label": label,
                        "value": round(float(raw_val), 2) if raw_val is not None else None,
                        "contribution": c_val,
                        "direction": direction,
                        "explanation": _describe_factor(feat, label, raw_val, c_val, stats.get(feat)),
                    }
                )
        except Exception:
            explanation_method = "Normalized Feature Attribution Fallback"
            spec = HAZARD_SPECS.get(hazard)
            keys = spec.key_features if spec else feature_cols[:6]
            for feat in keys:
                raw_val = features.get(feat)
                st = stats.get(feat, {})
                mean_v = st.get("mean", 0.0)
                std_v = max(st.get("std", 1.0), 1e-6)
                z = (float(raw_val) - mean_v) / std_v if raw_val is not None else 0.0
                c_val = round(float(np.clip(z * 0.08, -0.5, 0.5)), 4)
                direction = "increases_risk" if c_val > 0.01 else ("decreases_risk" if c_val < -0.01 else "neutral")
                shap_factors.append(
                    {
                        "feature": feat,
                        "label": FEATURE_LABELS.get(feat, feat),
                        "value": round(float(raw_val), 2) if raw_val is not None else None,
                        "contribution": c_val,
                        "direction": direction,
                        "explanation": _describe_factor(feat, FEATURE_LABELS.get(feat, feat), raw_val, c_val, st),
                    }
                )

        return {
            "available": True,
            "model_version": f"{artifact.get('model_version', '2026.1.0')} ({artifact.get('selected_model_name')})",
            "selected_model": artifact.get("selected_model_name", "unknown"),
            "probability": round(float(np.clip(prob, 0.0, 1.0)), 4),
            "ood_flags": ood_flags,
            "shap_factors": shap_factors,
            "explanation_method": explanation_method,
        }


def _describe_factor(
    feat: str,
    label: str,
    raw_val: float | None,
    contrib: float,
    stats: dict[str, float] | None,
) -> str:
    if raw_val is None or (isinstance(raw_val, float) and math.isnan(raw_val)):
        return f"{label} observation is missing (imputed during inference, increasing uncertainty)."
    val_fmt = round(float(raw_val), 2)
    baseline_txt = f" (all-day mean {round(float(stats['mean']), 1)})" if stats and "mean" in stats else ""
    if contrib > 0.005:
        return f"{label} at {val_fmt}{baseline_txt} pushes the hazard model output higher."
    if contrib < -0.005:
        return f"{label} at {val_fmt}{baseline_txt} remains below severe event thresholds, pulling the model output lower."
    return f"{label} at {val_fmt}{baseline_txt} has minimal net effect."


model_registry = ModelRegistry()
