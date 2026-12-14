"""Pydantic request and response schemas for DISASTERO."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

DisasterType = Literal[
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
]


class LocationOut(BaseModel):
    location_id: str
    location_name: str
    district: str
    state: str
    country: str
    latitude: float
    longitude: float
    elevation_m: float | None = None
    distance_to_river_km: float | None = None
    distance_to_coast_km: float | None = None
    population: int | None = None
    population_density: float | None = None
    drainage_capacity: float | None = None
    infrastructure_vulnerability: float | None = None
    shelter_count: int | None = None
    hospital_count: int | None = None
    vulnerability_index: float | None = None
    source: str
    is_synthetic: bool


class HistoricalEventOut(BaseModel):
    event_id: str
    location_id: str
    location_name: str | None = None
    state: str | None = None
    event_date: str
    event_type: str
    severity: str
    severity_score: float
    affected_population: int | None = None
    damage_estimate: float | None = None
    duration_days: int
    source: str
    source_url: str | None = None
    is_synthetic: bool
    data_quality: float


class RiskAssessRequest(BaseModel):
    location_id: str = Field(..., min_length=2, max_length=64)
    disaster_type: DisasterType = "flood"
    analysis_period: str | None = Field(default=None, description="Optional YYYY-MM or YYYY-MM-DD period")
    mode: Literal["historical", "scenario"] = "historical"
    include_synthetic: bool = True


class SimulationOverrides(BaseModel):
    rainfall_mm: float | None = Field(default=None, ge=0, le=1200)
    rainfall_3day_mm: float | None = Field(default=None, ge=0, le=2500)
    rainfall_7day_mm: float | None = Field(default=None, ge=0, le=4000)
    rainfall_duration_days: int | None = Field(default=None, ge=1, le=30)
    wind_speed_kmh: float | None = Field(default=None, ge=0, le=350)
    wind_gust_kmh: float | None = Field(default=None, ge=0, le=420)
    temperature_c: float | None = Field(default=None, ge=-20, le=60)
    river_water_level_m: float | None = Field(default=None, ge=0, le=30)
    soil_moisture: float | None = Field(default=None, ge=0, le=1)
    population_exposure_multiplier: float = Field(default=1.0, ge=0.2, le=3.0)
    drainage_capacity: float | None = Field(default=None, ge=0.05, le=1.0)


class RiskSimulateRequest(BaseModel):
    location_id: str
    disaster_type: DisasterType = "flood"
    overrides: SimulationOverrides


class RiskCompareRequest(BaseModel):
    location_ids: list[str] = Field(..., min_length=2, max_length=6)
    disaster_type: DisasterType = "flood"
    include_synthetic: bool = True


class ContributingFactor(BaseModel):
    feature: str
    label: str
    value: float | str | None = None
    contribution: float
    direction: Literal["increases_risk", "decreases_risk", "neutral"]
    explanation: str


class SubScores(BaseModel):
    hazard_weather_score: float
    historical_pattern_score: float
    vulnerability_score: float
    exposure_score: float
    ml_signal_probability: float | None = None


class DataCoverageReport(BaseModel):
    status: Literal["sufficient", "partial_coverage", "insufficient_data"]
    coverage_score: float
    missing_fields: list[str]
    freshness_note: str
    historical_sample_size: int
    real_events_count: int
    synthetic_events_count: int
    synthetic_data_proportion: float
    out_of_distribution_flags: list[str]
    model_applicability: str


class RiskAssessmentResponse(BaseModel):
    assessment_id: str
    location: LocationOut
    disaster_type: str
    assessment_mode: Literal["historical_analysis", "hypothetical_simulation"]
    hazard_support_status: Literal["validated_prototype", "experimental", "unavailable"]
    status: Literal["assessed", "insufficient_data"]
    risk_index: float | None = None
    risk_category: Literal["Low", "Moderate", "High", "Critical", "Unknown"]
    is_hypothetical: bool = False
    sub_scores: SubScores | None = None
    contributing_factors: list[ContributingFactor]
    supporting_evidence: dict[str, Any]
    historical_references: list[HistoricalEventOut]
    anomaly_summary: dict[str, Any]
    data_coverage: DataCoverageReport
    missing_information: list[str]
    model_version: str
    explanation_method: str
    source_attribution: list[str]
    assessment_timestamp: str
    preparedness_recommendations: list[str]
    limitations: list[str]
    disclaimer: str


class SimulationComparisonResponse(BaseModel):
    baseline: RiskAssessmentResponse
    simulated: RiskAssessmentResponse
    delta_risk_index: float | None = None
    unrealistic_flags: list[str]
    hypothetical_label: str


class PreparednessRequest(BaseModel):
    location_id: str
    disaster_type: DisasterType = "flood"
    profile_type: Literal["household", "school", "college", "hospital", "office", "community"] = "household"
    accessibility_needs: list[str] = Field(default_factory=list)
    available_resources: list[str] = Field(default_factory=list)
    scenario_level: Literal["routine", "elevated", "severe"] = "elevated"
    language: Literal["en", "hi", "or", "te"] = "en"


class AssistantChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    location_id: str | None = None
    disaster_type: DisasterType | None = None
    language: Literal["en", "hi", "or", "te"] = "en"
    history: list[dict[str, str]] = Field(default_factory=list)


class LoginRequest(BaseModel):
    email: str
    password: str
