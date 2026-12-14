# System & Modeling Assumptions (`ASSUMPTIONS.md`)

1. **Decision-Support Scope, Not Prediction Guarantee**: DISASTERO computes historical risk patterns, statistical anomaly indicators, and ML hazard-likelihood baselines from historical event records and meteorological observations. A Risk Index of `80/100` is a weighted multi-factor indicator score—never an 80% statistical probability of an imminent disaster or an official warning.
2. **Data Provenance Separation (`is_synthetic`)**:
   - Verified real-world Indian disaster records (sourced from NDMA, IMD cyclone/flood reports, PIB releases, and CWC historical summaries) are stored with `is_synthetic=false`, explicit `source` and `source_url`, and `null` for unverified granular metrics (e.g., exact localized damage estimates or unverified ward-level shelter inventories).
   - Seeded synthetic records (`seed=42`, `is_synthetic=true`) supplement multi-year non-disaster daily/windowed weather observations and regional hazard patterns so ML models can be trained and evaluated across positive and negative periods without fabricating real-world claims.
   - All API responses, training logs, backtest reports, and UI views separate real-only metrics from combined/synthetic metrics.
3. **Null Handling Principle**: Unknown static location infrastructure attributes (such as `drainage_capacity`, `shelter_count`, `hospital_count` for districts without verified open municipal APIs) remain `null` in `locations.csv` rather than guessed numbers. The Uncertainty Engine accounts for missing infrastructure metadata directly in `coverage_score` and `missing_fields`.
4. **Target-Leakage Prevention**:
   - Post-event impact attributes (`severity_score`, `affected_population`, `damage_estimate`, `duration_days`) are strictly excluded from prospective ML feature matrices.
   - Only pre-cutoff meteorological aggregates, static geographical attributes, seasonality encodings (`sin/cos` of month), and trailing prior-event counts are used as predictors.
5. **Initial Composite Risk Index Weights (Prototype Calibration)**:
   - Default Flood profile: `0.35 * Weather + 0.25 * Historical + 0.25 * Vulnerability + 0.15 * Exposure`.
   - Default Cyclone profile: `0.40 * Weather + 0.25 * Historical + 0.20 * Vulnerability + 0.15 * Exposure`.
   - When an ML hazard model has sufficient validated performance, ML hazard probability modulates the Weather/Hazard component transparently while keeping sub-scores inspectable.
   - Prototype categories: `0–29 Low`, `30–59 Moderate`, `60–79 High`, `80–100 Critical`. These are configurable calibration baselines, not statutory thresholds.
6. **Hazard Readiness Status**:
   - `flood` and `cyclone`: Full ML + composite + backtesting support.
   - `extreme_rainfall`, `heatwave`, `landslide`: Supported with lower historical sample sizes; tagged `experimental` until larger multi-decade district observations are ingested.
   - `drought`, `thunderstorm`, `coastal_flooding`, `storm_surge`, `wildfire`: Extensible schema & preparedness guidance available; risk scoring explicitly marks model status as `experimental` or `insufficient_data` where event density is below minimum threshold.
7. **Alert Feed & Forecast Integrity**:
   - Cached historical datasets include explicit `last_updated` timestamps.
   - Offline mode serves only preparedness checklists and cached historical metadata; cached weather forecasts or expired alerts are never presented as active current information.
   - If the NDMA SACHET RSS feed is unreachable, the UI explicitly displays `"Official alert feed unavailable"` and never implies absence of hazard.
