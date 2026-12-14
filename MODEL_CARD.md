# DISASTERO — Model Card (`MODEL_CARD.md`)

## 1. Model Overview
- **Version:** `2026.1.0`
- **Architecture:** Separate hazard-specific binary classifiers trained on 19 pre-event meteorological, geographic, seasonal, and trailing-history features (`ml/training/train_and_backtest.py`), paired with a transparent composite risk index (`0–100`) and SHAP (`TreeExplainer` / `LinearExplainer`) local feature attribution.
- **Evaluated Candidates:** Logistic Regression (`class_weight="balanced"`), Random Forest (`class_weight="balanced"`), Gradient Boosting, and XGBoost (`scale_pos_weight`).
- **Selection Criterion:** Chronological holdout PR-AUC & F1 (`train <= 2022-12-31`, `test >= 2023-01-01`).

## 2. Target-Leakage Prevention
Post-disaster impact columns (`severity_score`, `affected_population`, `damage_estimate`, `duration_days`) are strictly excluded from the feature matrix. All rolling-origin historical backtests train only on rows dated strictly prior to each evaluation year.

## 3. Holdout Evaluation Results (Observed on `>= 2023` Split)
| Hazard | Status | Selected Model | F1 (All) | Precision | Recall | PR-AUC | Brier Score | Real Holdout Positives |
|---|---|---|---|---|---|---|---|---|
| `flood` | Validated Prototype | `random_forest` | `0.9892` | `0.9787` | `1.0000` | `0.9986` | `0.0020` | 2 (`TP=2, FN=0`) |
| `cyclone` | Validated Prototype | `random_forest` | `0.9714` | `1.0000` | `0.9444` | `0.9815` | `0.0013` | 2 (`TP=1, FN=1`) |
| `extreme_rainfall` | Experimental | `random_forest` | `1.0000` | `1.0000` | `1.0000` | `1.0000` | `0.0009` | 0 (Synthetic only in holdout) |
| `heatwave` | Experimental | `random_forest` | `0.9474` | `1.0000` | `0.9000` | `0.9007` | `0.0008` | 0 (Synthetic only in holdout) |
| `landslide` | Experimental | `logistic_regression` | `0.8571` | `1.0000` | `0.7500` | `0.8750` | `0.0007` | 1 (`TP=0, FN=1`) |

## 4. Rolling-Origin Historical Backtesting (All 309 Events + 3,600 Non-Event Periods)
- **Overall:** 300 / 309 events detected (`recall = 0.9709`), 106 false alarms (`FPR = 0.0294`), `Brier = 0.0211`.
- **Verified Real Events Only (`30` documented events with NASA POWER observations):**
  - 23 / 30 detected (`recall = 0.7667`), 7 missed (`FNR = 0.2333`), `Brier = 0.0207`.
  - **Root Causes of Missed Real Events:**
    1. Upstream dam/reservoir releases (e.g., 2011 Mahanadi/Hirakud floods in Cuttack & Kendrapara; 2018 Idukki dam releases) where local rain alone understates downstream river flooding.
    2. Coarse 0.5° × 0.625° NASA POWER grid smoothing of mesoscale cyclone cores (e.g., Nisarga 2020, Mandous 2022, Michaung 2023) and localized cloudbursts (Wayanad 2024).
- **Early Period Handling:** 84 early events lacking >= 15 prior positive training samples were evaluated using the transparent rule-based baseline and explicitly flagged rather than excluded.

## 5. Intended Use & Limitations
- **Intended Use:** Preparedness prioritization, historical evidence exploration, educational planning, and hypothetical scenario comparison.
- **Out-of-Scope:** Emergency evacuation issuance, real-time life-safety alerting, or treating the 0–100 Risk Index as a probability percentage.
