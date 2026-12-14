"""Disaster-specific configurations, prototype weightings, and safe bounds."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ReadinessStatus = Literal["validated_prototype", "experimental", "unavailable"]


@dataclass(frozen=True)
class HazardSpec:
    hazard_type: str
    display_name: str
    support_status: ReadinessStatus
    description: str
    weights: dict[str, float]  # weather, historical, vulnerability, exposure
    key_features: list[str]
    realistic_bounds: dict[str, tuple[float, float]]


HAZARD_SPECS: dict[str, HazardSpec] = {
    "flood": HazardSpec(
        hazard_type="flood",
        display_name="Riverine & Urban Flood",
        support_status="validated_prototype",
        description="Assesses multi-day rainfall accumulation, river stage, soil saturation, elevation, and basin vulnerability.",
        weights={"weather": 0.35, "historical": 0.25, "vulnerability": 0.25, "exposure": 0.15},
        key_features=[
            "rainfall_3day_mm",
            "rainfall_7day_mm",
            "river_water_level_m",
            "soil_moisture",
            "elevation_m",
            "distance_to_river_km",
            "rainfall_mm",
            "vulnerability_index",
        ],
        realistic_bounds={
            "rainfall_mm": (0.0, 950.0),
            "rainfall_3day_mm": (0.0, 1800.0),
            "rainfall_7day_mm": (0.0, 2800.0),
            "river_water_level_m": (0.1, 20.0),
            "soil_moisture": (0.02, 1.0),
        },
    ),
    "cyclone": HazardSpec(
        hazard_type="cyclone",
        display_name="Tropical Cyclone & Gale",
        support_status="validated_prototype",
        description="Assesses sustained wind speeds, peak gusts, sea-level pressure drops, coastal proximity, and coastal exposure.",
        weights={"weather": 0.40, "historical": 0.25, "vulnerability": 0.20, "exposure": 0.15},
        key_features=[
            "wind_speed_kmh",
            "wind_gust_kmh",
            "atmospheric_pressure_hpa",
            "distance_to_coast_km",
            "rainfall_mm",
            "humidity_percent",
            "vulnerability_index",
        ],
        realistic_bounds={
            "wind_speed_kmh": (0.0, 285.0),
            "wind_gust_kmh": (0.0, 340.0),
            "atmospheric_pressure_hpa": (900.0, 1035.0),
            "rainfall_mm": (0.0, 750.0),
        },
    ),
    "extreme_rainfall": HazardSpec(
        hazard_type="extreme_rainfall",
        display_name="Extreme Rainfall / Cloudburst",
        support_status="experimental",
        description="Experimental indicator tracking 24-hour and 3-day downpour anomalies and drainage strain.",
        weights={"weather": 0.45, "historical": 0.20, "vulnerability": 0.20, "exposure": 0.15},
        key_features=["rainfall_mm", "rainfall_3day_mm", "humidity_percent", "soil_moisture"],
        realistic_bounds={"rainfall_mm": (0.0, 950.0), "rainfall_3day_mm": (0.0, 1800.0)},
    ),
    "heatwave": HazardSpec(
        hazard_type="heatwave",
        display_name="Heatwave & Thermal Stress",
        support_status="experimental",
        description="Experimental indicator tracking high ambient temperature extremes, low humidity, and urban exposure.",
        weights={"weather": 0.45, "historical": 0.20, "vulnerability": 0.20, "exposure": 0.15},
        key_features=["temperature_c", "humidity_percent", "population_density"],
        realistic_bounds={"temperature_c": (10.0, 53.0), "humidity_percent": (5.0, 100.0)},
    ),
    "landslide": HazardSpec(
        hazard_type="landslide",
        display_name="Rainfall-Triggered Landslide",
        support_status="experimental",
        description="Experimental terrain indicator combining steep elevation proxy, soil saturation, and multi-day downpour.",
        weights={"weather": 0.40, "historical": 0.20, "vulnerability": 0.30, "exposure": 0.10},
        key_features=["rainfall_3day_mm", "soil_moisture", "elevation_m", "rainfall_7day_mm"],
        realistic_bounds={"rainfall_3day_mm": (0.0, 1600.0), "soil_moisture": (0.05, 1.0)},
    ),
    "drought": HazardSpec(
        hazard_type="drought",
        display_name="Agricultural & Meteorological Drought",
        support_status="unavailable",
        description="Preparedness guidance available; multi-year standardized precipitation index dataset not yet ingested.",
        weights={"weather": 0.40, "historical": 0.25, "vulnerability": 0.20, "exposure": 0.15},
        key_features=["rainfall_7day_mm", "soil_moisture", "temperature_c"],
        realistic_bounds={},
    ),
    "thunderstorm": HazardSpec(
        hazard_type="thunderstorm",
        display_name="Severe Thunderstorm & Lightning",
        support_status="unavailable",
        description="Preparedness guidance available; sub-hourly convective/lightning strike feeds are not yet connected.",
        weights={"weather": 0.45, "historical": 0.20, "vulnerability": 0.20, "exposure": 0.15},
        key_features=["wind_gust_kmh", "rainfall_mm", "humidity_percent"],
        realistic_bounds={},
    ),
    "coastal_flooding": HazardSpec(
        hazard_type="coastal_flooding",
        display_name="Coastal & Tidal Flooding",
        support_status="experimental",
        description="Experimental coastal proximity indicator; tide-gauge telemetry is not connected.",
        weights={"weather": 0.35, "historical": 0.25, "vulnerability": 0.25, "exposure": 0.15},
        key_features=["distance_to_coast_km", "elevation_m", "wind_speed_kmh", "rainfall_mm"],
        realistic_bounds={},
    ),
    "storm_surge": HazardSpec(
        hazard_type="storm_surge",
        display_name="Cyclonic Storm Surge",
        support_status="experimental",
        description="Experimental surge proxy derived from cyclone wind speed, pressure drop, and coastal elevation.",
        weights={"weather": 0.45, "historical": 0.20, "vulnerability": 0.20, "exposure": 0.15},
        key_features=["wind_speed_kmh", "atmospheric_pressure_hpa", "distance_to_coast_km", "elevation_m"],
        realistic_bounds={},
    ),
    "wildfire": HazardSpec(
        hazard_type="wildfire",
        display_name="Forest & Brush Wildfire",
        support_status="unavailable",
        description="Preparedness guidance available; active satellite thermal anomaly / FSI feed not yet connected.",
        weights={"weather": 0.45, "historical": 0.20, "vulnerability": 0.20, "exposure": 0.15},
        key_features=["temperature_c", "humidity_percent", "wind_speed_kmh"],
        realistic_bounds={},
    ),
}

FEATURE_LABELS: dict[str, str] = {
    "rainfall_mm": "24h Rainfall",
    "rainfall_3day_mm": "3-Day Cumulative Rainfall",
    "rainfall_7day_mm": "7-Day Cumulative Rainfall",
    "wind_speed_kmh": "Sustained Wind Speed",
    "wind_gust_kmh": "Peak Wind Gust",
    "temperature_c": "Ambient Temperature",
    "humidity_percent": "Relative Humidity",
    "atmospheric_pressure_hpa": "Sea-Level Pressure",
    "river_water_level_m": "River Gauge Level",
    "soil_moisture": "Soil Saturation",
    "elevation_m": "Site Elevation",
    "distance_to_river_km": "Distance to River",
    "distance_to_coast_km": "Distance to Coastline",
    "population_density": "Population Density",
    "vulnerability_index": "Baseline Vulnerability Index",
    "month_sin": "Seasonal Cycle (Sin)",
    "month_cos": "Seasonal Cycle (Cos)",
    "prior_90d_events": "Prior 90-Day Hazard Count",
    "prior_365d_events": "Prior 12-Month Hazard Count",
}
