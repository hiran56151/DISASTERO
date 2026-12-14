export type DisasterType =
  | "flood"
  | "cyclone"
  | "heatwave"
  | "landslide"
  | "extreme_rainfall"
  | "drought"
  | "thunderstorm"
  | "coastal_flooding"
  | "storm_surge"
  | "wildfire";

export type RiskCategory = "Low" | "Moderate" | "High" | "Critical" | "Unknown";
export type LanguageCode = "en" | "hi" | "or" | "te";

export interface LocationItem {
  location_id: string;
  location_name: string;
  district: string;
  state: string;
  country: string;
  latitude: number;
  longitude: number;
  elevation_m: number | null;
  distance_to_river_km: number | null;
  distance_to_coast_km: number | null;
  population: number | null;
  population_density: number | null;
  drainage_capacity: number | null;
  infrastructure_vulnerability: number | null;
  shelter_count: number | null;
  hospital_count: number | null;
  vulnerability_index: number | null;
  source: string;
  is_synthetic: boolean;
}

export interface HistoricalEventItem {
  event_id: string;
  location_id: string;
  location_name?: string | null;
  state?: string | null;
  event_date: string;
  event_type: string;
  severity: string;
  severity_score: number;
  affected_population: number | null;
  damage_estimate: number | null;
  duration_days: number;
  source: string;
  source_url: string | null;
  is_synthetic: boolean;
  data_quality: number;
}

export interface ContributingFactor {
  feature: string;
  label: string;
  value: number | string | null;
  contribution: number;
  direction: "increases_risk" | "decreases_risk" | "neutral";
  explanation: string;
}

export interface SubScores {
  hazard_weather_score: number;
  historical_pattern_score: number;
  vulnerability_score: number;
  exposure_score: number;
  ml_signal_probability: number | null;
}

export interface DataCoverageReport {
  status: "sufficient" | "partial_coverage" | "insufficient_data";
  coverage_score: number;
  missing_fields: string[];
  freshness_note: string;
  historical_sample_size: number;
  real_events_count: number;
  synthetic_events_count: number;
  synthetic_data_proportion: number;
  out_of_distribution_flags: string[];
  model_applicability: string;
}

export interface RiskAssessmentResponse {
  assessment_id: string;
  location: LocationItem;
  disaster_type: string;
  assessment_mode: "historical_analysis" | "hypothetical_simulation";
  hazard_support_status: "validated_prototype" | "experimental" | "unavailable";
  status: "assessed" | "insufficient_data";
  risk_index: number | null;
  risk_category: RiskCategory;
  is_hypothetical: boolean;
  sub_scores: SubScores | null;
  contributing_factors: ContributingFactor[];
  supporting_evidence: Record<string, unknown>;
  historical_references: HistoricalEventItem[];
  anomaly_summary: {
    status: string;
    anomalies: Array<{
      metric: string;
      label: string;
      observed: number;
      baseline_mean: number;
      baseline_std: number;
      z_score: number;
      severity: string;
    }>;
    baseline_sample_size?: number;
    method: string;
  };
  data_coverage: DataCoverageReport;
  missing_information: string[];
  model_version: string;
  explanation_method: string;
  source_attribution: string[];
  assessment_timestamp: string;
  preparedness_recommendations: string[];
  limitations: string[];
  disclaimer: string;
}

export interface SimulationComparisonResponse {
  baseline: RiskAssessmentResponse;
  simulated: RiskAssessmentResponse;
  delta_risk_index: number | null;
  unrealistic_flags: string[];
  hypothetical_label: string;
}

export interface DisasterTypeSpec {
  hazard_type: DisasterType;
  display_name: string;
  support_status: "validated_prototype" | "experimental" | "unavailable";
  description: string;
  weights: Record<string, number>;
  key_features: string[];
}
