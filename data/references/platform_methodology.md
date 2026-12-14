# DISASTERO — Methodology, Model & Uncertainty Reference

## Risk Index vs. Probability
- The DISASTERO Risk Index (0–100) is a weighted decision-support indicator combining Meteorological Hazard Indicators, Historical Hazard Density, Geographical Vulnerability, and Population Exposure.
- A score of 80/100 does **not** mean an 80% statistical probability of a disaster occurring.
- Prototype score categories: 0–29 (Low), 30–59 (Moderate), 60–79 (High), 80–100 (Critical).

## Model Separation & Data Provenance
- Separate ML classifiers are trained for Flood (`flood`) and Cyclone (`cyclone`), with experimental models for Extreme Rainfall (`extreme_rainfall`), Heatwave (`heatwave`), and Landslide (`landslide`).
- Training strictly excludes post-disaster impact variables (`severity_score`, `affected_population`, `damage_estimate`, `duration_days`) to prevent target leakage.
- Verified real-world disaster events (`is_synthetic=false`) and seeded synthetic records (`is_synthetic=true`, seed 42) are tagged explicitly across CSV datasets, API responses, backtesting reports, and UI indicators.

## Handling Missing Data & Uncertainty
- Whenever critical weather observations or location metadata are missing, DISASTERO records `missing_fields`, lowers `coverage_score`, and returns `insufficient_data` if coverage drops below safe assessment thresholds.
- An unavailable external alert feed or missing historical observations must never be interpreted as confirmation that no hazard exists.
