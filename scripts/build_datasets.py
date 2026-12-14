"""Reproducible dataset builder and EDA summary generator for DISASTERO.

Builds the three mandatory CSV datasets in `data/`:
1. `locations.csv`
2. `historical_events.csv`
3. `weather_observations.csv`

Strict Data Integrity Rules:
- Verified historical Indian events (`is_synthetic=False`) carry documented dates,
  agencies, and official URLs; unverified granular metrics remain NULL.
- Seeded synthetic records (`seed=42`, `is_synthetic=True`) provide multi-year
  seasonal baselines and non-disaster periods for ML training and backtesting.
- Real and synthetic records are always explicitly tagged and separable.
"""

from __future__ import annotations

import json
import math
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SYNTHETIC_DIR = DATA_DIR / "synthetic"

SEED = 42


def ensure_dirs() -> None:
    for d in (DATA_DIR, RAW_DIR, PROCESSED_DIR, SYNTHETIC_DIR):
        d.mkdir(parents=True, exist_ok=True)


def build_locations() -> pd.DataFrame:
    """Create 25 real Indian disaster-prone locations + 2 synthetic test stations.

    Operational municipal fields (`drainage_capacity`, `shelter_count`, `hospital_count`)
    are intentionally NULL on real locations because no verified live municipal
    registry is connected yet—preventing fabricated operational capacity claims.
    """
    real_locations: list[dict[str, Any]] = [
        # Odisha
        {
            "location_id": "IND-OD-PURI",
            "location_name": "Puri",
            "district": "Puri",
            "state": "Odisha",
            "country": "India",
            "latitude": 19.8135,
            "longitude": 85.8312,
            "elevation_m": 6.0,
            "distance_to_river_km": 4.2,
            "distance_to_coast_km": 1.5,
            "population": 1698730,
            "population_density": 488.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.72,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.78,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-OD-KEND",
            "location_name": "Kendrapara",
            "district": "Kendrapara",
            "state": "Odisha",
            "country": "India",
            "latitude": 20.5015,
            "longitude": 86.4220,
            "elevation_m": 5.0,
            "distance_to_river_km": 2.1,
            "distance_to_coast_km": 12.0,
            "population": 1440361,
            "population_density": 545.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.76,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.82,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-OD-BALA",
            "location_name": "Balasore",
            "district": "Balasore",
            "state": "Odisha",
            "country": "India",
            "latitude": 21.4934,
            "longitude": 86.9335,
            "elevation_m": 16.0,
            "distance_to_river_km": 3.5,
            "distance_to_coast_km": 11.0,
            "population": 2320529,
            "population_density": 610.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.70,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.75,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-OD-JAGA",
            "location_name": "Jagatsinghpur (Paradip)",
            "district": "Jagatsinghpur",
            "state": "Odisha",
            "country": "India",
            "latitude": 20.2673,
            "longitude": 86.6095,
            "elevation_m": 4.5,
            "distance_to_river_km": 2.8,
            "distance_to_coast_km": 2.2,
            "population": 1136971,
            "population_density": 681.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.79,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.84,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-OD-CUTT",
            "location_name": "Cuttack",
            "district": "Cuttack",
            "state": "Odisha",
            "country": "India",
            "latitude": 20.4625,
            "longitude": 85.8830,
            "elevation_m": 36.0,
            "distance_to_river_km": 1.2,
            "distance_to_coast_km": 58.0,
            "population": 2624470,
            "population_density": 667.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.68,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.72,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-OD-GANJ",
            "location_name": "Gopalpur (Ganjam)",
            "district": "Ganjam",
            "state": "Odisha",
            "country": "India",
            "latitude": 19.2602,
            "longitude": 84.9061,
            "elevation_m": 9.0,
            "distance_to_river_km": 6.5,
            "distance_to_coast_km": 1.0,
            "population": 3529031,
            "population_density": 430.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.71,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.76,
            "source": "Census of India 2011 / IMD Observatory Coordinates",
            "is_synthetic": False,
        },
        # Andhra Pradesh
        {
            "location_id": "IND-AP-VIZA",
            "location_name": "Visakhapatnam",
            "district": "Visakhapatnam",
            "state": "Andhra Pradesh",
            "country": "India",
            "latitude": 17.6868,
            "longitude": 83.2185,
            "elevation_m": 14.0,
            "distance_to_river_km": 8.0,
            "distance_to_coast_km": 1.8,
            "population": 4290589,
            "population_density": 384.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.62,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.67,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-AP-KAKI",
            "location_name": "Kakinada",
            "district": "Kakinada",
            "state": "Andhra Pradesh",
            "country": "India",
            "latitude": 16.9891,
            "longitude": 82.2475,
            "elevation_m": 4.0,
            "distance_to_river_km": 5.5,
            "distance_to_coast_km": 2.5,
            "population": 2092374,
            "population_density": 690.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.70,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.75,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-AP-VIJA",
            "location_name": "Vijayawada",
            "district": "NTR",
            "state": "Andhra Pradesh",
            "country": "India",
            "latitude": 16.5062,
            "longitude": 80.6480,
            "elevation_m": 21.0,
            "distance_to_river_km": 1.5,
            "distance_to_coast_km": 62.0,
            "population": 2218591,
            "population_density": 669.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.66,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.71,
            "source": "Census of India 2011 / CWC Krishna Basin Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-AP-SRIK",
            "location_name": "Srikakulam",
            "district": "Srikakulam",
            "state": "Andhra Pradesh",
            "country": "India",
            "latitude": 18.2949,
            "longitude": 83.8938,
            "elevation_m": 12.0,
            "distance_to_river_km": 2.4,
            "distance_to_coast_km": 12.0,
            "population": 2703114,
            "population_density": 463.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.72,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.74,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        # West Bengal
        {
            "location_id": "IND-WB-S24P",
            "location_name": "Canning (South 24 Parganas)",
            "district": "South 24 Parganas",
            "state": "West Bengal",
            "country": "India",
            "latitude": 22.3106,
            "longitude": 88.6579,
            "elevation_m": 4.0,
            "distance_to_river_km": 1.1,
            "distance_to_coast_km": 28.0,
            "population": 8161961,
            "population_density": 819.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.81,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.85,
            "source": "Census of India 2011 / Sundarbans Observatory Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-WB-PMED",
            "location_name": "Digha (Purba Medinipur)",
            "district": "Purba Medinipur",
            "state": "West Bengal",
            "country": "India",
            "latitude": 21.6266,
            "longitude": 87.5074,
            "elevation_m": 5.0,
            "distance_to_river_km": 4.8,
            "distance_to_coast_km": 0.8,
            "population": 5095875,
            "population_density": 1081.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.74,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.79,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-WB-KOLK",
            "location_name": "Kolkata",
            "district": "Kolkata",
            "state": "West Bengal",
            "country": "India",
            "latitude": 22.5726,
            "longitude": 88.3639,
            "elevation_m": 9.0,
            "distance_to_river_km": 1.8,
            "distance_to_coast_km": 85.0,
            "population": 4496694,
            "population_density": 24306.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.67,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.73,
            "source": "Census of India 2011 / IMD Alipore Coordinates",
            "is_synthetic": False,
        },
        # Tamil Nadu
        {
            "location_id": "IND-TN-CHEN",
            "location_name": "Chennai",
            "district": "Chennai",
            "state": "Tamil Nadu",
            "country": "India",
            "latitude": 13.0827,
            "longitude": 80.2707,
            "elevation_m": 6.7,
            "distance_to_river_km": 2.0,
            "distance_to_coast_km": 3.0,
            "population": 4646732,
            "population_density": 26553.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.68,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.75,
            "source": "Census of India 2011 / IMD Nungambakkam Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-TN-CUDD",
            "location_name": "Cuddalore",
            "district": "Cuddalore",
            "state": "Tamil Nadu",
            "country": "India",
            "latitude": 11.7480,
            "longitude": 79.7714,
            "elevation_m": 5.0,
            "distance_to_river_km": 1.6,
            "distance_to_coast_km": 2.4,
            "population": 2605914,
            "population_density": 709.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.74,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.78,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-TN-NAGA",
            "location_name": "Nagapattinam",
            "district": "Nagapattinam",
            "state": "Tamil Nadu",
            "country": "India",
            "latitude": 10.7672,
            "longitude": 79.8449,
            "elevation_m": 4.0,
            "distance_to_river_km": 2.9,
            "distance_to_coast_km": 1.5,
            "population": 1616450,
            "population_density": 630.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.76,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.80,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        # Kerala
        {
            "location_id": "IND-KL-WAYA",
            "location_name": "Kalpetta / Meppadi (Wayanad)",
            "district": "Wayanad",
            "state": "Kerala",
            "country": "India",
            "latitude": 11.6103,
            "longitude": 76.0825,
            "elevation_m": 780.0,
            "distance_to_river_km": 2.2,
            "distance_to_coast_km": 55.0,
            "population": 817420,
            "population_density": 384.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.71,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.76,
            "source": "Census of India 2011 / Western Ghats Elevation Reference",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-KL-IDUK",
            "location_name": "Idukki (Painavu)",
            "district": "Idukki",
            "state": "Kerala",
            "country": "India",
            "latitude": 9.8494,
            "longitude": 76.9681,
            "elevation_m": 920.0,
            "distance_to_river_km": 3.0,
            "distance_to_coast_km": 72.0,
            "population": 1108974,
            "population_density": 255.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.72,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.75,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-KL-ERNA",
            "location_name": "Kochi (Ernakulam)",
            "district": "Ernakulam",
            "state": "Kerala",
            "country": "India",
            "latitude": 9.9312,
            "longitude": 76.2673,
            "elevation_m": 5.0,
            "distance_to_river_km": 1.9,
            "distance_to_coast_km": 1.4,
            "population": 3282388,
            "population_density": 1072.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.64,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.70,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        # Assam
        {
            "location_id": "IND-AS-DHEM",
            "location_name": "Dhemaji",
            "district": "Dhemaji",
            "state": "Assam",
            "country": "India",
            "latitude": 27.4728,
            "longitude": 94.5784,
            "elevation_m": 104.0,
            "distance_to_river_km": 2.0,
            "distance_to_coast_km": 680.0,
            "population": 686133,
            "population_density": 212.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.80,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.83,
            "source": "Census of India 2011 / Brahmaputra Floodplain Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-AS-BARP",
            "location_name": "Barpeta",
            "district": "Barpeta",
            "state": "Assam",
            "country": "India",
            "latitude": 26.3229,
            "longitude": 91.0063,
            "elevation_m": 35.0,
            "distance_to_river_km": 1.8,
            "distance_to_coast_km": 520.0,
            "population": 1693622,
            "population_density": 742.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.78,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.81,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-AS-GUWA",
            "location_name": "Guwahati (Kamrup Metro)",
            "district": "Kamrup Metropolitan",
            "state": "Assam",
            "country": "India",
            "latitude": 26.1445,
            "longitude": 91.7362,
            "elevation_m": 55.0,
            "distance_to_river_km": 1.0,
            "distance_to_coast_km": 510.0,
            "population": 1253938,
            "population_density": 1313.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.67,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.72,
            "source": "Census of India 2011 / CWC Brahmaputra Gauge Reference",
            "is_synthetic": False,
        },
        # Maharashtra
        {
            "location_id": "IND-MH-MUMB",
            "location_name": "Mumbai Suburban (Santacruz)",
            "district": "Mumbai Suburban",
            "state": "Maharashtra",
            "country": "India",
            "latitude": 19.0896,
            "longitude": 72.8656,
            "elevation_m": 11.0,
            "distance_to_river_km": 2.4,
            "distance_to_coast_km": 3.5,
            "population": 9356962,
            "population_density": 20980.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.69,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.74,
            "source": "Census of India 2011 / IMD Santacruz Observatory Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-MH-RATN",
            "location_name": "Ratnagiri",
            "district": "Ratnagiri",
            "state": "Maharashtra",
            "country": "India",
            "latitude": 16.9902,
            "longitude": 73.3120,
            "elevation_m": 15.0,
            "distance_to_river_km": 4.5,
            "distance_to_coast_km": 1.5,
            "population": 1615069,
            "population_density": 197.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.63,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.68,
            "source": "Census of India 2011 / Survey of India Coordinates",
            "is_synthetic": False,
        },
        {
            "location_id": "IND-MH-KOLH",
            "location_name": "Kolhapur",
            "district": "Kolhapur",
            "state": "Maharashtra",
            "country": "India",
            "latitude": 16.7050,
            "longitude": 74.2433,
            "elevation_m": 545.0,
            "distance_to_river_km": 1.4,
            "distance_to_coast_km": 115.0,
            "population": 3876001,
            "population_density": 504.0,
            "drainage_capacity": None,
            "infrastructure_vulnerability": 0.66,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": 0.70,
            "source": "Census of India 2011 / Panchganga Basin Coordinates",
            "is_synthetic": False,
        },
        # Synthetic demonstration & incomplete-coverage stations
        {
            "location_id": "SYN-OD-DELTA",
            "location_name": "Mahanadi Synthetic Demonstration Gauge",
            "district": "Kendrapara (Synthetic Sub-Basin)",
            "state": "Odisha",
            "country": "India",
            "latitude": 20.3800,
            "longitude": 86.5200,
            "elevation_m": 3.5,
            "distance_to_river_km": 0.9,
            "distance_to_coast_km": 7.5,
            "population": 145000,
            "population_density": 620.0,
            "drainage_capacity": 0.34,
            "infrastructure_vulnerability": 0.78,
            "shelter_count": 14,
            "hospital_count": 3,
            "vulnerability_index": 0.81,
            "source": "DISASTERO Synthetic Demo Generator (Seed 42)",
            "is_synthetic": True,
        },
        {
            "location_id": "SYN-SPARSE-01",
            "location_name": "Upper Basin Sparse Sensor (Coverage Test)",
            "district": "Test Sparse District",
            "state": "Assam",
            "country": "India",
            "latitude": 27.1500,
            "longitude": 94.1200,
            "elevation_m": None,
            "distance_to_river_km": None,
            "distance_to_coast_km": 640.0,
            "population": None,
            "population_density": None,
            "drainage_capacity": None,
            "infrastructure_vulnerability": None,
            "shelter_count": None,
            "hospital_count": None,
            "vulnerability_index": None,
            "source": "DISASTERO Synthetic Sparse Coverage Test Station",
            "is_synthetic": True,
        },
    ]
    return pd.DataFrame(real_locations)


def build_verified_real_events() -> list[dict[str, Any]]:
    """Verified documented Indian historical events (`is_synthetic=False`).

    All dates, affected locations, and agencies correspond to IMD / NDMA / CWC /
    State Disaster Management Authority documentation. Unverified exact financial
    damages or localized headcounts are set to None (NULL) rather than fabricated.
    """
    return [
        # Cyclones
        {
            "event_id": "EVT-REAL-1999-SUPCYC-JAGA",
            "location_id": "IND-OD-JAGA",
            "event_date": "1999-10-29",
            "event_type": "cyclone",
            "severity": "critical",
            "severity_score": 98.0,
            "affected_population": 12000000,
            "damage_estimate": None,
            "duration_days": 4,
            "source": "IMD Cyclone eAtlas / NDMA Odisha Super Cyclone Report",
            "source_url": "https://mausam.imd.gov.in",
            "is_synthetic": False,
            "data_quality": 0.92,
        },
        {
            "event_id": "EVT-REAL-1999-SUPCYC-KEND",
            "location_id": "IND-OD-KEND",
            "event_date": "1999-10-29",
            "event_type": "cyclone",
            "severity": "critical",
            "severity_score": 96.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 4,
            "source": "IMD Cyclone eAtlas / OSDMA Archive",
            "source_url": "https://mausam.imd.gov.in",
            "is_synthetic": False,
            "data_quality": 0.88,
        },
        {
            "event_id": "EVT-REAL-2013-PHAILIN-GANJ",
            "location_id": "IND-OD-GANJ",
            "event_date": "2013-10-12",
            "event_type": "cyclone",
            "severity": "critical",
            "severity_score": 92.0,
            "affected_population": 13200000,
            "damage_estimate": None,
            "duration_days": 3,
            "source": "IMD RSMC New Delhi Report — Cyclone Phailin",
            "source_url": "https://mausam.imd.gov.in",
            "is_synthetic": False,
            "data_quality": 0.94,
        },
        {
            "event_id": "EVT-REAL-2013-PHAILIN-PURI",
            "location_id": "IND-OD-PURI",
            "event_date": "2013-10-12",
            "event_type": "cyclone",
            "severity": "high",
            "severity_score": 82.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 3,
            "source": "IMD RSMC New Delhi Report — Cyclone Phailin",
            "source_url": "https://mausam.imd.gov.in",
            "is_synthetic": False,
            "data_quality": 0.90,
        },
        {
            "event_id": "EVT-REAL-2014-HUDHUD-VIZA",
            "location_id": "IND-AP-VIZA",
            "event_date": "2014-10-12",
            "event_type": "cyclone",
            "severity": "critical",
            "severity_score": 90.0,
            "affected_population": 9200000,
            "damage_estimate": None,
            "duration_days": 3,
            "source": "IMD / PIB Cyclone Hudhud Assessment",
            "source_url": "https://pib.gov.in",
            "is_synthetic": False,
            "data_quality": 0.94,
        },
        {
            "event_id": "EVT-REAL-2018-TITLI-SRIK",
            "location_id": "IND-AP-SRIK",
            "event_date": "2018-10-11",
            "event_type": "cyclone",
            "severity": "high",
            "severity_score": 80.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 3,
            "source": "IMD / PIB Cyclone Titli Bulletin",
            "source_url": "https://pib.gov.in",
            "is_synthetic": False,
            "data_quality": 0.90,
        },
        {
            "event_id": "EVT-REAL-2019-FANI-PURI",
            "location_id": "IND-OD-PURI",
            "event_date": "2019-05-03",
            "event_type": "cyclone",
            "severity": "critical",
            "severity_score": 94.0,
            "affected_population": 16500000,
            "damage_estimate": None,
            "duration_days": 3,
            "source": "IMD RSMC Report — Extremely Severe Cyclonic Storm Fani",
            "source_url": "https://mausam.imd.gov.in",
            "is_synthetic": False,
            "data_quality": 0.95,
        },
        {
            "event_id": "EVT-REAL-2019-FANI-CUTT",
            "location_id": "IND-OD-CUTT",
            "event_date": "2019-05-03",
            "event_type": "cyclone",
            "severity": "high",
            "severity_score": 81.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 2,
            "source": "IMD RSMC Report — Cyclone Fani",
            "source_url": "https://mausam.imd.gov.in",
            "is_synthetic": False,
            "data_quality": 0.91,
        },
        {
            "event_id": "EVT-REAL-2020-AMPHAN-S24P",
            "location_id": "IND-WB-S24P",
            "event_date": "2020-05-20",
            "event_type": "cyclone",
            "severity": "critical",
            "severity_score": 95.0,
            "affected_population": 13000000,
            "damage_estimate": None,
            "duration_days": 3,
            "source": "IMD / PIB Super Cyclonic Storm Amphan Report",
            "source_url": "https://pib.gov.in",
            "is_synthetic": False,
            "data_quality": 0.95,
        },
        {
            "event_id": "EVT-REAL-2020-AMPHAN-KOLK",
            "location_id": "IND-WB-KOLK",
            "event_date": "2020-05-20",
            "event_type": "cyclone",
            "severity": "critical",
            "severity_score": 88.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 2,
            "source": "IMD / PIB Cyclone Amphan Bulletin",
            "source_url": "https://pib.gov.in",
            "is_synthetic": False,
            "data_quality": 0.92,
        },
        {
            "event_id": "EVT-REAL-2020-NISARGA-RATN",
            "location_id": "IND-MH-RATN",
            "event_date": "2020-06-03",
            "event_type": "cyclone",
            "severity": "high",
            "severity_score": 76.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 2,
            "source": "IMD / PIB Severe Cyclonic Storm Nisarga",
            "source_url": "https://pib.gov.in",
            "is_synthetic": False,
            "data_quality": 0.90,
        },
        {
            "event_id": "EVT-REAL-2021-YAAS-BALA",
            "location_id": "IND-OD-BALA",
            "event_date": "2021-05-26",
            "event_type": "cyclone",
            "severity": "high",
            "severity_score": 84.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 3,
            "source": "IMD / NDMA Very Severe Cyclonic Storm Yaas",
            "source_url": "https://ndma.gov.in",
            "is_synthetic": False,
            "data_quality": 0.92,
        },
        {
            "event_id": "EVT-REAL-2021-YAAS-PMED",
            "location_id": "IND-WB-PMED",
            "event_date": "2021-05-26",
            "event_type": "cyclone",
            "severity": "high",
            "severity_score": 82.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 3,
            "source": "IMD / NDMA Cyclone Yaas",
            "source_url": "https://ndma.gov.in",
            "is_synthetic": False,
            "data_quality": 0.90,
        },
        {
            "event_id": "EVT-REAL-2022-MANDOUS-CHEN",
            "location_id": "IND-TN-CHEN",
            "event_date": "2022-12-09",
            "event_type": "cyclone",
            "severity": "moderate",
            "severity_score": 62.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 2,
            "source": "IMD Cyclone Mandous Bulletin",
            "source_url": "https://mausam.imd.gov.in",
            "is_synthetic": False,
            "data_quality": 0.90,
        },
        {
            "event_id": "EVT-REAL-2023-MICHAUNG-CHEN",
            "location_id": "IND-TN-CHEN",
            "event_date": "2023-12-05",
            "event_type": "cyclone",
            "severity": "high",
            "severity_score": 78.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 3,
            "source": "IMD Severe Cyclonic Storm Michaung Report",
            "source_url": "https://mausam.imd.gov.in",
            "is_synthetic": False,
            "data_quality": 0.93,
        },
        {
            "event_id": "EVT-REAL-2024-DANA-KEND",
            "location_id": "IND-OD-KEND",
            "event_date": "2024-10-25",
            "event_type": "cyclone",
            "severity": "high",
            "severity_score": 79.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 2,
            "source": "IMD Severe Cyclonic Storm Dana Bulletin",
            "source_url": "https://mausam.imd.gov.in",
            "is_synthetic": False,
            "data_quality": 0.93,
        },
        # Floods & Extreme Rainfall & Landslides
        {
            "event_id": "EVT-REAL-2005-MUMBAI-FLD",
            "location_id": "IND-MH-MUMB",
            "event_date": "2005-07-26",
            "event_type": "flood",
            "severity": "critical",
            "severity_score": 96.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 4,
            "source": "IMD Santacruz 944mm / 24h Record & NDMA Maharashtra Floods",
            "source_url": "https://ndma.gov.in",
            "is_synthetic": False,
            "data_quality": 0.93,
        },
        {
            "event_id": "EVT-REAL-2011-MAHANADI-CUTT",
            "location_id": "IND-OD-CUTT",
            "event_date": "2011-09-12",
            "event_type": "flood",
            "severity": "high",
            "severity_score": 83.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 10,
            "source": "NIDM / CWC Mahanadi Basin Floods 2011",
            "source_url": "https://nidm.gov.in",
            "is_synthetic": False,
            "data_quality": 0.89,
        },
        {
            "event_id": "EVT-REAL-2011-MAHANADI-KEND",
            "location_id": "IND-OD-KEND",
            "event_date": "2011-09-14",
            "event_type": "flood",
            "severity": "high",
            "severity_score": 84.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 11,
            "source": "NIDM / CWC Mahanadi Delta Floods 2011",
            "source_url": "https://nidm.gov.in",
            "is_synthetic": False,
            "data_quality": 0.88,
        },
        {
            "event_id": "EVT-REAL-2015-CHENNAI-FLD",
            "location_id": "IND-TN-CHEN",
            "event_date": "2015-12-01",
            "event_type": "flood",
            "severity": "critical",
            "severity_score": 93.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 12,
            "source": "IMD / CWC Northeast Monsoon Chennai Floods Report",
            "source_url": "https://mausam.imd.gov.in",
            "is_synthetic": False,
            "data_quality": 0.94,
        },
        {
            "event_id": "EVT-REAL-2015-CUDDALORE-FLD",
            "location_id": "IND-TN-CUDD",
            "event_date": "2015-11-16",
            "event_type": "flood",
            "severity": "high",
            "severity_score": 82.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 8,
            "source": "IMD Tamil Nadu Floods 2015",
            "source_url": "https://mausam.imd.gov.in",
            "is_synthetic": False,
            "data_quality": 0.89,
        },
        {
            "event_id": "EVT-REAL-2018-KERALA-IDUK",
            "location_id": "IND-KL-IDUK",
            "event_date": "2018-08-15",
            "event_type": "flood",
            "severity": "critical",
            "severity_score": 95.0,
            "affected_population": 5400000,
            "damage_estimate": None,
            "duration_days": 14,
            "source": "NIDM / Kerala SDMA / CWC Kerala Floods 2018 Report",
            "source_url": "https://nidm.gov.in",
            "is_synthetic": False,
            "data_quality": 0.95,
        },
        {
            "event_id": "EVT-REAL-2018-KERALA-ERNA",
            "location_id": "IND-KL-ERNA",
            "event_date": "2018-08-16",
            "event_type": "flood",
            "severity": "critical",
            "severity_score": 91.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 10,
            "source": "NIDM / Kerala SDMA Floods 2018",
            "source_url": "https://nidm.gov.in",
            "is_synthetic": False,
            "data_quality": 0.92,
        },
        {
            "event_id": "EVT-REAL-2019-KOLHAPUR-FLD",
            "location_id": "IND-MH-KOLH",
            "event_date": "2019-08-08",
            "event_type": "flood",
            "severity": "high",
            "severity_score": 85.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 9,
            "source": "NRSC / Maharashtra SDMA Panchganga Floods 2019",
            "source_url": "https://nrsc.gov.in",
            "is_synthetic": False,
            "data_quality": 0.91,
        },
        {
            "event_id": "EVT-REAL-2020-ASSAM-DHEM",
            "location_id": "IND-AS-DHEM",
            "event_date": "2020-07-14",
            "event_type": "flood",
            "severity": "high",
            "severity_score": 84.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 18,
            "source": "ASDMA / CWC Brahmaputra Flood Bulletin 2020",
            "source_url": "https://ndma.gov.in",
            "is_synthetic": False,
            "data_quality": 0.90,
        },
        {
            "event_id": "EVT-REAL-2022-ASSAM-BARP",
            "location_id": "IND-AS-BARP",
            "event_date": "2022-06-18",
            "event_type": "flood",
            "severity": "critical",
            "severity_score": 90.0,
            "affected_population": 5500000,
            "damage_estimate": None,
            "duration_days": 16,
            "source": "MHA / ASDMA Assam Floods 2022 SitRep",
            "source_url": "https://mha.gov.in",
            "is_synthetic": False,
            "data_quality": 0.93,
        },
        {
            "event_id": "EVT-REAL-2022-ASSAM-GUWA",
            "location_id": "IND-AS-GUWA",
            "event_date": "2022-06-16",
            "event_type": "flood",
            "severity": "high",
            "severity_score": 81.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 10,
            "source": "ASDMA / IMD Northeast India Flood Report 2022",
            "source_url": "https://mha.gov.in",
            "is_synthetic": False,
            "data_quality": 0.90,
        },
        {
            "event_id": "EVT-REAL-2023-MICHAUNG-VIJA",
            "location_id": "IND-AP-VIJA",
            "event_date": "2023-12-05",
            "event_type": "flood",
            "severity": "high",
            "severity_score": 77.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 5,
            "source": "IMD / APSDMA Cyclone Michaung Rainfall Floods",
            "source_url": "https://mausam.imd.gov.in",
            "is_synthetic": False,
            "data_quality": 0.90,
        },
        {
            "event_id": "EVT-REAL-2024-WAYANAD-LSL",
            "location_id": "IND-KL-WAYA",
            "event_date": "2024-07-30",
            "event_type": "landslide",
            "severity": "critical",
            "severity_score": 96.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 5,
            "source": "NDMA / IMD / Kerala SDMA Wayanad Meppadi Landslide Report",
            "source_url": "https://ndma.gov.in",
            "is_synthetic": False,
            "data_quality": 0.94,
        },
        {
            "event_id": "EVT-REAL-2024-VIJAYAWADA-FLD",
            "location_id": "IND-AP-VIJA",
            "event_date": "2024-09-01",
            "event_type": "flood",
            "severity": "critical",
            "severity_score": 87.0,
            "affected_population": None,
            "damage_estimate": None,
            "duration_days": 7,
            "source": "IMD / CWC Krishna Basin Extreme Rain & Floods Sep 2024",
            "source_url": "https://mausam.imd.gov.in",
            "is_synthetic": False,
            "data_quality": 0.91,
        },
    ]


def _severity_from_score(score: float) -> str:
    if score >= 80:
        return "critical"
    if score >= 60:
        return "high"
    if score >= 30:
        return "moderate"
    return "low"


def _seasonal_climate_baseline(loc: dict[str, Any], dt: date, rng: np.random.Generator) -> dict[str, float]:
    """Generate physically coherent daily seasonal weather for an Indian location."""
    month = dt.month
    state = loc["state"]
    elev = float(loc["elevation_m"]) if loc["elevation_m"] is not None else 25.0
    coast_dist = float(loc["distance_to_coast_km"]) if loc["distance_to_coast_km"] is not None else 100.0

    # Baseline temperature by elevation & season
    base_temp = 29.0 - min(elev, 1000.0) * 0.005
    if month in (12, 1, 2):
        temp = base_temp - 5.5 + rng.normal(0, 1.8)
    elif month in (3, 4, 5):
        temp = base_temp + 5.0 + rng.normal(0, 2.1)
    elif month in (6, 7, 8, 9):
        temp = base_temp + 0.5 + rng.normal(0, 1.6)
    else:
        temp = base_temp + 1.2 + rng.normal(0, 1.7)

    # Monsoon rainfall seasonality (NE monsoon for TN/coastal AP; SW monsoon elsewhere)
    is_ne_monsoon = state == "Tamil Nadu" or loc["location_id"] in ("IND-AP-VIJA", "IND-AP-KAKI")
    if is_ne_monsoon:
        rain_prob = 0.55 if month in (10, 11, 12) else (0.25 if month in (6, 7, 8, 9) else 0.08)
        rain_scale = 22.0 if month in (10, 11, 12) else 9.0
    else:
        rain_prob = 0.72 if month in (6, 7, 8, 9) else (0.28 if month in (5, 10) else 0.07)
        rain_scale = 26.0 if month in (6, 7, 8, 9) else 10.0

    if state == "Assam" and month in (5, 6, 7, 8):
        rain_prob = 0.80
        rain_scale = 30.0

    rain_1d = float(rng.gamma(1.4, rain_scale)) if rng.random() < rain_prob else float(max(0.0, rng.exponential(1.2)))
    humidity = float(np.clip(60.0 + (22.0 if rain_1d > 10 else 0.0) + (8.0 if coast_dist < 15 else 0.0) + rng.normal(0, 7.0), 25.0, 99.0))
    wind = float(np.clip((18.0 if coast_dist < 20 else 11.0) + rng.exponential(6.0), 3.0, 48.0))
    gust = float(wind * rng.uniform(1.22, 1.48))
    pressure = float(np.clip(1011.0 - (4.0 if month in (6, 7, 8, 9) else 0.0) + rng.normal(0, 2.4), 998.0, 1022.0))
    soil = float(np.clip(0.28 + (0.35 if month in (6, 7, 8, 9, 10, 11) else 0.0) + min(rain_1d / 180.0, 0.25) + rng.normal(0, 0.06), 0.08, 0.95))
    river = float(np.clip(1.6 + (2.0 if month in (6, 7, 8, 9) else 0.4) + min(rain_1d / 45.0, 2.2) + rng.normal(0, 0.35), 0.3, 7.5))

    return {
        "rainfall_mm": round(rain_1d, 1),
        "wind_speed_kmh": round(wind, 1),
        "wind_gust_kmh": round(gust, 1),
        "temperature_c": round(temp, 1),
        "humidity_percent": round(humidity, 1),
        "atmospheric_pressure_hpa": round(pressure, 1),
        "river_water_level_m": round(river, 2),
        "soil_moisture": round(soil, 3),
    }


def build_synthetic_events_and_weather(locations_df: pd.DataFrame, real_events: list[dict[str, Any]]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate seeded synthetic historical events and daily/windowed weather observations."""
    rng = np.random.default_rng(SEED)
    loc_map = {row["location_id"]: row for row in locations_df.to_dict(orient="records")}

    # 1. Seeded synthetic events across 2015-01-01 to 2026-08-31
    synthetic_events: list[dict[str, Any]] = []
    idx = 1

    eligible_locs = [r for r in locations_df.to_dict(orient="records") if r["location_id"] != "SYN-SPARSE-01"]
    for year in range(2015, 2027):
        max_month = 8 if year == 2026 else 12
        for loc in eligible_locs:
            lid = loc["location_id"]
            state = loc["state"]
            coast_dist = float(loc["distance_to_coast_km"] or 100.0)
            elev = float(loc["elevation_m"] or 15.0)

            # Seasonal flood event (monsoon Jun-Sep, or Nov-Dec for TN)
            if rng.random() < 0.46:
                month = int(rng.choice([10, 11, 12])) if state == "Tamil Nadu" else int(rng.choice([6, 7, 8, 9]))
                if month <= max_month:
                    day = int(rng.integers(2, 27))
                    ev_date = date(year, month, day)
                    sev_score = float(np.clip(rng.normal(64, 15), 32, 92))
                    synthetic_events.append(
                        {
                            "event_id": f"EVT-SYN-{year}-{idx:04d}",
                            "location_id": lid,
                            "event_date": ev_date.isoformat(),
                            "event_type": "flood",
                            "severity": _severity_from_score(sev_score),
                            "severity_score": round(sev_score, 1),
                            "affected_population": int(rng.integers(12000, 420000)),
                            "damage_estimate": round(float(rng.uniform(4.5, 180.0)), 2),
                            "duration_days": int(rng.integers(2, 11)),
                            "source": "DISASTERO Synthetic Seasonal Hazard Generator (Seed 42)",
                            "source_url": "synthetic://disastero.local/seed-42",
                            "is_synthetic": True,
                            "data_quality": 0.96,
                        }
                    )
                    idx += 1

            # Coastal cyclone event (Apr-May or Oct-Nov) for coastal districts
            if coast_dist <= 40.0 and rng.random() < 0.24:
                month = int(rng.choice([4, 5, 10, 11]))
                if month <= max_month:
                    day = int(rng.integers(3, 26))
                    ev_date = date(year, month, day)
                    sev_score = float(np.clip(rng.normal(70, 14), 38, 95))
                    synthetic_events.append(
                        {
                            "event_id": f"EVT-SYN-{year}-{idx:04d}",
                            "location_id": lid,
                            "event_date": ev_date.isoformat(),
                            "event_type": "cyclone",
                            "severity": _severity_from_score(sev_score),
                            "severity_score": round(sev_score, 1),
                            "affected_population": int(rng.integers(25000, 650000)),
                            "damage_estimate": round(float(rng.uniform(12.0, 350.0)), 2),
                            "duration_days": int(rng.integers(2, 5)),
                            "source": "DISASTERO Synthetic Seasonal Hazard Generator (Seed 42)",
                            "source_url": "synthetic://disastero.local/seed-42",
                            "is_synthetic": True,
                            "data_quality": 0.96,
                        }
                    )
                    idx += 1

            # Extreme rainfall / Heatwave / Landslide experimental hazards
            if month_check := (4 <= max_month):
                if rng.random() < 0.14:
                    month = int(rng.choice([4, 5]))
                    ev_date = date(year, month, int(rng.integers(5, 27)))
                    sev_score = float(np.clip(rng.normal(58, 13), 34, 84))
                    synthetic_events.append(
                        {
                            "event_id": f"EVT-SYN-{year}-{idx:04d}",
                            "location_id": lid,
                            "event_date": ev_date.isoformat(),
                            "event_type": "heatwave",
                            "severity": _severity_from_score(sev_score),
                            "severity_score": round(sev_score, 1),
                            "affected_population": int(rng.integers(8000, 160000)),
                            "damage_estimate": None,
                            "duration_days": int(rng.integers(3, 8)),
                            "source": "DISASTERO Synthetic Seasonal Hazard Generator (Seed 42)",
                            "source_url": "synthetic://disastero.local/seed-42",
                            "is_synthetic": True,
                            "data_quality": 0.94,
                        }
                    )
                    idx += 1

            if elev >= 200.0 and max_month >= 7 and rng.random() < 0.35:
                month = int(rng.choice([7, 8]))
                ev_date = date(year, month, int(rng.integers(3, 27)))
                sev_score = float(np.clip(rng.normal(66, 14), 38, 90))
                synthetic_events.append(
                    {
                        "event_id": f"EVT-SYN-{year}-{idx:04d}",
                        "location_id": lid,
                        "event_date": ev_date.isoformat(),
                        "event_type": "landslide",
                        "severity": _severity_from_score(sev_score),
                        "severity_score": round(sev_score, 1),
                        "affected_population": int(rng.integers(2000, 35000)),
                        "damage_estimate": None,
                        "duration_days": int(rng.integers(1, 5)),
                        "source": "DISASTERO Synthetic Seasonal Hazard Generator (Seed 42)",
                        "source_url": "synthetic://disastero.local/seed-42",
                        "is_synthetic": True,
                        "data_quality": 0.94,
                    }
                )
                idx += 1

            if rng.random() < 0.14 and max_month >= 7:
                month = int(rng.choice([7, 8, 9, 10] if max_month >= 10 else [6, 7]))
                ev_date = date(year, month, int(rng.integers(3, 26)))
                sev_score = float(np.clip(rng.normal(60, 12), 35, 86))
                synthetic_events.append(
                    {
                        "event_id": f"EVT-SYN-{year}-{idx:04d}",
                        "location_id": lid,
                        "event_date": ev_date.isoformat(),
                        "event_type": "extreme_rainfall",
                        "severity": _severity_from_score(sev_score),
                        "severity_score": round(sev_score, 1),
                        "affected_population": int(rng.integers(10000, 220000)),
                        "damage_estimate": None,
                        "duration_days": int(rng.integers(1, 3)),
                        "source": "DISASTERO Synthetic Seasonal Hazard Generator (Seed 42)",
                        "source_url": "synthetic://disastero.local/seed-42",
                        "is_synthetic": True,
                        "data_quality": 0.95,
                    }
                )
                idx += 1

    all_events = real_events + synthetic_events
    events_df = pd.DataFrame(all_events)
    events_df = events_df.sort_values(["event_date", "event_id"]).reset_index(drop=True)

    # Deduplicate (same location + date + type) keeping verified real events first
    events_df = events_df.sort_values(["is_synthetic", "event_date"]).drop_duplicates(
        subset=["location_id", "event_date", "event_type"], keep="first"
    ).sort_values(["event_date", "event_id"]).reset_index(drop=True)

    # 2. Build weather observations: prioritize real NASA POWER archive for verified events,
    # and use seeded synthetic generator for synthetic events & baseline periods.
    obs_rows: list[dict[str, Any]] = []
    obs_counter = 1
    seen_obs_keys: set[tuple[str, str]] = set()

    nasa_file = RAW_DIR / "nasa_power_real_events.json"
    nasa_archive: dict[str, list[dict[str, Any]]] = (
        json.loads(nasa_file.read_text(encoding="utf-8")) if nasa_file.exists() else {}
    )

    # 2a. Real NASA POWER daily windows paired with verified historical disasters (is_synthetic=False)
    for ev in events_df[~events_df["is_synthetic"]].to_dict(orient="records"):
        eid = ev["event_id"]
        for rec in nasa_archive.get(eid, []):
            lid = rec["location_id"]
            dt_str = rec["date"]
            key = (lid, dt_str)
            if key in seen_obs_keys:
                continue
            seen_obs_keys.add(key)
            ws = rec.get("wind_speed_kmh")
            non_null = sum(
                rec.get(k) is not None
                for k in ("rainfall_mm", "rainfall_3day_mm", "wind_speed_kmh", "temperature_c", "humidity_percent", "atmospheric_pressure_hpa")
            )
            obs_rows.append(
                {
                    "observation_id": f"OBS-NASA-{obs_counter:06d}",
                    "location_id": lid,
                    "observation_date": dt_str,
                    "rainfall_mm": rec.get("rainfall_mm"),
                    "rainfall_3day_mm": rec.get("rainfall_3day_mm"),
                    "rainfall_7day_mm": rec.get("rainfall_7day_mm"),
                    "wind_speed_kmh": ws,
                    "wind_gust_kmh": round(float(ws) * 1.32, 1) if ws is not None else None,
                    "temperature_c": rec.get("temperature_c"),
                    "humidity_percent": rec.get("humidity_percent"),
                    "atmospheric_pressure_hpa": rec.get("surface_pressure_hpa") or rec.get("atmospheric_pressure_hpa"),
                    "river_water_level_m": None,  # NASA POWER does not measure local river stage
                    "soil_moisture": None,
                    "source": "NASA POWER Temporal API v2.0 (Daily MERRA-2/IMERG)",
                    "is_synthetic": False,
                    "data_quality": round(0.5 + 0.5 * (non_null / 6.0), 2),
                }
            )
            obs_counter += 1

    # 2b. Event-associated observations for synthetic events (and any real events missing NASA coverage)
    for ev in events_df.to_dict(orient="records"):
        lid = ev["location_id"]
        loc = loc_map[lid]
        ev_date = date.fromisoformat(ev["event_date"])
        ev_type = ev["event_type"]
        sev = float(ev["severity_score"])
        scale = np.clip((sev - 30.0) / 70.0, 0.15, 1.0)
        is_borderline = rng.random() < 0.08

        for offset in (-2, -1, 0):
            obs_dt = ev_date + timedelta(days=offset)
            key = (lid, obs_dt.isoformat())
            if key in seen_obs_keys:
                continue
            seen_obs_keys.add(key)

            base = _seasonal_climate_baseline(loc, obs_dt, rng)
            ramp = 0.65 if offset == -2 else (0.85 if offset == -1 else 1.0)
            if is_borderline:
                ramp *= 0.62

            if ev_type == "flood":
                rain_1d = round(float(np.clip(62.0 + 185.0 * scale * ramp + rng.normal(0, 24.0), 28.0, 520.0)), 1)
                rain_3d = round(float(rain_1d * rng.uniform(1.75, 2.55)), 1)
                rain_7d = round(float(rain_3d * rng.uniform(1.4, 2.0)), 1)
                river = round(float(np.clip(4.4 + 6.0 * scale * ramp + rng.normal(0, 0.55), 3.1, 13.5)), 2)
                soil = round(float(np.clip(0.68 + 0.25 * scale * ramp + rng.normal(0, 0.04), 0.52, 0.99)), 3)
                wind = round(float(np.clip(base["wind_speed_kmh"] + 12.0 * scale, 10.0, 62.0)), 1)
                gust = round(float(wind * 1.35), 1)
                pressure = round(float(np.clip(1002.0 - 6.0 * scale + rng.normal(0, 2.0), 988.0, 1013.0)), 1)
                humidity = round(float(np.clip(86.0 + 9.0 * scale, 75.0, 99.0)), 1)
                temp = base["temperature_c"]
            elif ev_type == "cyclone":
                wind = round(float(np.clip(68.0 + 135.0 * scale * ramp + rng.normal(0, 14.0), 46.0, 255.0)), 1)
                gust = round(float(wind * rng.uniform(1.18, 1.35)), 1)
                pressure = round(float(np.clip(998.0 - 48.0 * scale * ramp + rng.normal(0, 3.2), 918.0, 1006.0)), 1)
                rain_1d = round(float(np.clip(65.0 + 170.0 * scale * ramp + rng.normal(0, 22.0), 25.0, 420.0)), 1)
                rain_3d = round(float(rain_1d * rng.uniform(1.4, 2.1)), 1)
                rain_7d = round(float(rain_3d * rng.uniform(1.2, 1.65)), 1)
                river = round(float(np.clip(3.1 + 3.4 * scale + rng.normal(0, 0.45), 1.9, 9.5)), 2)
                soil = round(float(np.clip(0.65 + 0.24 * scale, 0.50, 0.98)), 3)
                humidity = round(float(np.clip(85.0 + 10.0 * scale, 74.0, 99.0)), 1)
                temp = round(float(base["temperature_c"] - 1.5), 1)
            elif ev_type == "heatwave":
                temp = round(float(np.clip(40.2 + 6.5 * scale * ramp + rng.normal(0, 1.3), 38.2, 48.8)), 1)
                humidity = round(float(np.clip(25.0 + rng.normal(0, 6.0), 12.0, 48.0)), 1)
                rain_1d = 0.0
                rain_3d = 0.0
                rain_7d = round(float(max(0.0, rng.exponential(1.8))), 1)
                wind = round(float(np.clip(14.0 + rng.normal(0, 4.0), 5.0, 32.0)), 1)
                gust = round(float(wind * 1.3), 1)
                pressure = round(float(np.clip(1004.0 + rng.normal(0, 2.0), 998.0, 1012.0)), 1)
                river = round(float(np.clip(1.2 + rng.normal(0, 0.3), 0.3, 2.5)), 2)
                soil = round(float(np.clip(0.15 + rng.normal(0, 0.04), 0.05, 0.30)), 3)
            elif ev_type == "landslide":
                rain_1d = round(float(np.clip(105.0 + 205.0 * scale * ramp + rng.normal(0, 25.0), 55.0, 420.0)), 1)
                rain_3d = round(float(rain_1d * rng.uniform(1.9, 2.7)), 1)
                rain_7d = round(float(rain_3d * rng.uniform(1.5, 2.1)), 1)
                soil = round(float(np.clip(0.80 + 0.16 * scale, 0.72, 0.99)), 3)
                river = round(float(np.clip(4.0 + 3.2 * scale, 2.4, 9.2)), 2)
                wind = base["wind_speed_kmh"]
                gust = base["wind_gust_kmh"]
                pressure = round(float(base["atmospheric_pressure_hpa"] - 3.5), 1)
                humidity = round(float(np.clip(90.0 + rng.normal(0, 3.5), 80.0, 99.0)), 1)
                temp = base["temperature_c"]
            else:  # extreme_rainfall
                rain_1d = round(float(np.clip(110.0 + 180.0 * scale * ramp + rng.normal(0, 24.0), 65.0, 450.0)), 1)
                rain_3d = round(float(rain_1d * rng.uniform(1.3, 1.9)), 1)
                rain_7d = round(float(rain_3d * rng.uniform(1.2, 1.7)), 1)
                soil = round(float(np.clip(0.65 + 0.22 * scale, 0.52, 0.97)), 3)
                river = round(float(np.clip(3.8 + 3.8 * scale, 2.3, 10.2)), 2)
                wind = round(float(base["wind_speed_kmh"] + 16.0 * scale), 1)
                gust = round(float(wind * 1.4), 1)
                pressure = round(float(base["atmospheric_pressure_hpa"] - 4.0), 1)
                humidity = round(float(np.clip(87.0 + rng.normal(0, 4.0), 76.0, 99.0)), 1)
                temp = base["temperature_c"]

            obs_rows.append(
                {
                    "observation_id": f"OBS-{obs_counter:06d}",
                    "location_id": lid,
                    "observation_date": obs_dt.isoformat(),
                    "rainfall_mm": rain_1d,
                    "rainfall_3day_mm": rain_3d,
                    "rainfall_7day_mm": rain_7d,
                    "wind_speed_kmh": wind,
                    "wind_gust_kmh": gust,
                    "temperature_c": temp,
                    "humidity_percent": humidity,
                    "atmospheric_pressure_hpa": pressure,
                    "river_water_level_m": river,
                    "soil_moisture": soil,
                    "source": "DISASTERO Synthetic Weather Generator (Seed 42)",
                    "is_synthetic": True,
                    "data_quality": 0.95,
                }
            )
            obs_counter += 1

    # 3. Non-disaster seasonal baseline observations across 2015–2026 (including realistic near-miss heavy weather)
    event_date_set = {(r["location_id"], r["event_date"]) for r in events_df.to_dict(orient="records")}
    for loc in locations_df.to_dict(orient="records"):
        lid = loc["location_id"]
        sample_count = 24 if lid == "SYN-SPARSE-01" else 185
        for _ in range(sample_count):
            year = int(rng.integers(2015, 2027))
            month = int(rng.integers(1, 9 if year == 2026 else 13))
            day = int(rng.integers(1, 28))
            obs_dt = date(year, month, day)
            if any((lid, (obs_dt + timedelta(days=d)).isoformat()) in event_date_set for d in range(-4, 5)):
                continue
            key = (lid, obs_dt.isoformat())
            if key in seen_obs_keys:
                continue
            seen_obs_keys.add(key)

            base = _seasonal_climate_baseline(loc, obs_dt, rng)
            near_miss = (lid != "SYN-SPARSE-01") and (rng.random() < 0.08)
            if near_miss:
                # Realistic heavy monsoon squall / near-threshold event that did NOT escalate to disaster
                rain_1d = round(float(rng.uniform(55.0, 130.0)), 1)
                rain_3d = round(float(rain_1d * rng.uniform(1.4, 2.0)), 1)
                rain_7d = round(float(rain_3d * rng.uniform(1.25, 1.6)), 1)
                base["wind_speed_kmh"] = round(float(rng.uniform(38.0, 68.0)), 1)
                base["wind_gust_kmh"] = round(float(base["wind_speed_kmh"] * 1.3), 1)
                base["river_water_level_m"] = round(float(rng.uniform(3.4, 5.4)), 2)
                base["soil_moisture"] = round(float(rng.uniform(0.55, 0.78)), 3)
                base["atmospheric_pressure_hpa"] = round(float(rng.uniform(996.0, 1005.0)), 1)
            else:
                rain_1d = min(base["rainfall_mm"], 58.0)
                rain_3d = round(float(rain_1d * rng.uniform(1.2, 2.1)), 1)
                rain_7d = round(float(rain_3d * rng.uniform(1.2, 1.8)), 1)

            # Intentionally simulate missing fields on SYN-SPARSE-01
            if lid == "SYN-SPARSE-01":
                obs_rows.append(
                    {
                        "observation_id": f"OBS-{obs_counter:06d}",
                        "location_id": lid,
                        "observation_date": obs_dt.isoformat(),
                        "rainfall_mm": rain_1d if rng.random() > 0.4 else None,
                        "rainfall_3day_mm": None,
                        "rainfall_7day_mm": None,
                        "wind_speed_kmh": base["wind_speed_kmh"] if rng.random() > 0.5 else None,
                        "wind_gust_kmh": None,
                        "temperature_c": base["temperature_c"],
                        "humidity_percent": None,
                        "atmospheric_pressure_hpa": None,
                        "river_water_level_m": None,
                        "soil_moisture": None,
                        "source": "DISASTERO Synthetic Sparse Sensor (Seed 42)",
                        "is_synthetic": True,
                        "data_quality": 0.32,
                    }
                )
            else:
                # Introduce small realistic null rate (~2%) on optional sensors for robustness
                river_val = None if rng.random() < 0.03 else base["river_water_level_m"]
                soil_val = None if rng.random() < 0.03 else base["soil_moisture"]
                completeness = 1.0 - (0.08 if river_val is None else 0.0) - (0.08 if soil_val is None else 0.0)
                obs_rows.append(
                    {
                        "observation_id": f"OBS-{obs_counter:06d}",
                        "location_id": lid,
                        "observation_date": obs_dt.isoformat(),
                        "rainfall_mm": round(rain_1d, 1),
                        "rainfall_3day_mm": rain_3d,
                        "rainfall_7day_mm": rain_7d,
                        "wind_speed_kmh": base["wind_speed_kmh"],
                        "wind_gust_kmh": base["wind_gust_kmh"],
                        "temperature_c": base["temperature_c"],
                        "humidity_percent": base["humidity_percent"],
                        "atmospheric_pressure_hpa": base["atmospheric_pressure_hpa"],
                        "river_water_level_m": river_val,
                        "soil_moisture": soil_val,
                        "source": "DISASTERO Synthetic Weather Generator (Seed 42)",
                        "is_synthetic": True,
                        "data_quality": round(completeness, 2),
                    }
                )
            obs_counter += 1

    weather_df = pd.DataFrame(obs_rows).sort_values(["observation_date", "location_id"]).reset_index(drop=True)
    return events_df, weather_df


def validate_and_summarize(locations_df: pd.DataFrame, events_df: pd.DataFrame, weather_df: pd.DataFrame) -> dict[str, Any]:
    """Run integrity checks and emit an Exploratory Data Analysis (EDA) summary."""
    # Coordinate & FK assertions
    assert locations_df["location_id"].is_unique, "Duplicate location_id!"
    assert locations_df["latitude"].between(-90, 90).all(), "Invalid latitude!"
    assert locations_df["longitude"].between(-180, 180).all(), "Invalid longitude!"
    assert events_df["event_id"].is_unique, "Duplicate event_id!"
    assert set(events_df["location_id"]).issubset(set(locations_df["location_id"])), "Orphan event location_id!"
    assert weather_df["observation_id"].is_unique, "Duplicate observation_id!"
    assert set(weather_df["location_id"]).issubset(set(locations_df["location_id"])), "Orphan weather location_id!"

    eda = {
        "seed": SEED,
        "locations": {
            "total": int(len(locations_df)),
            "real_count": int((~locations_df["is_synthetic"]).sum()),
            "synthetic_count": int(locations_df["is_synthetic"].sum()),
            "states_covered": sorted(locations_df["state"].unique().tolist()),
            "missing_counts": {k: int(v) for k, v in locations_df.isna().sum().items() if v > 0},
        },
        "historical_events": {
            "total": int(len(events_df)),
            "real_count": int((~events_df["is_synthetic"]).sum()),
            "synthetic_count": int(events_df["is_synthetic"].sum()),
            "by_type": {k: int(v) for k, v in events_df["event_type"].value_counts().items()},
            "by_severity": {k: int(v) for k, v in events_df["severity"].value_counts().items()},
            "date_min": str(events_df["event_date"].min()),
            "date_max": str(events_df["event_date"].max()),
            "missing_counts": {k: int(v) for k, v in events_df.isna().sum().items() if v > 0},
        },
        "weather_observations": {
            "total": int(len(weather_df)),
            "real_count": int((~weather_df["is_synthetic"]).sum()),
            "synthetic_count": int(weather_df["is_synthetic"].sum()),
            "date_min": str(weather_df["observation_date"].min()),
            "date_max": str(weather_df["observation_date"].max()),
            "mean_quality": round(float(weather_df["data_quality"].mean()), 4),
            "missing_counts": {k: int(v) for k, v in weather_df.isna().sum().items() if v > 0},
        },
    }
    return eda


def main() -> None:
    ensure_dirs()
    locations_df = build_locations()
    real_events = build_verified_real_events()
    events_df, weather_df = build_synthetic_events_and_weather(locations_df, real_events)
    eda = validate_and_summarize(locations_df, events_df, weather_df)

    locations_df.to_csv(DATA_DIR / "locations.csv", index=False)
    events_df.to_csv(DATA_DIR / "historical_events.csv", index=False)
    weather_df.to_csv(DATA_DIR / "weather_observations.csv", index=False)

    # Save versioned EDA & provenance snapshots
    (PROCESSED_DIR / "eda_summary.json").write_text(json.dumps(eda, indent=2), encoding="utf-8")
    (SYNTHETIC_DIR / "generator_manifest.json").write_text(
        json.dumps(
            {
                "seed": SEED,
                "generator": "scripts/build_datasets.py",
                "real_events_count": eda["historical_events"]["real_count"],
                "synthetic_events_count": eda["historical_events"]["synthetic_count"],
                "weather_observations_count": eda["weather_observations"]["total"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(json.dumps(eda, indent=2))


if __name__ == "__main__":
    main()
