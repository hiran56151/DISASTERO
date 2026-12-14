# DISASTERO — Data Dictionary (`DATA_DICTIONARY.md`)

All datasets reside in `data/` and undergo schema, coordinate, date, outlier, duplicate, and missingness validation via `backend/app/services/data_validator.py`.

## 1. `data/locations.csv`
| Field | Type | Constraints / Unit | Nullable | Description |
|---|---|---|---|---|
| `location_id` | string | Unique primary key | No | Stable identifier (e.g. `IND-OD-PURI`) |
| `location_name` | string | Non-empty | No | City, coastal block, or monitoring area name |
| `district` | string | Non-empty | No | Administrative district |
| `state` | string | Non-empty | No | State or union territory |
| `country` | string | ISO country name | No | Country (extensible globally; initial focus India) |
| `latitude` | float | `-90.0` to `90.0` | No | WGS84 decimal latitude |
| `longitude` | float | `-180.0` to `180.0` | No | WGS84 decimal longitude |
| `elevation_m` | float | `>= -50` meters | Yes | Elevation above mean sea level |
| `distance_to_river_km` | float | `>= 0` km | Yes | Approximate proximity to nearest major river/basin |
| `distance_to_coast_km` | float | `>= 0` km | Yes | Approximate distance to coastline |
| `population` | integer | `>= 0` | Yes | Reference population count (Census baseline or `null` if unknown) |
| `population_density` | float | `>= 0` persons/km² | Yes | Population density |
| `drainage_capacity` | float | `0.0` to `1.0` | Yes | Normalized drainage index (`null` when municipal telemetry unavailable) |
| `infrastructure_vulnerability` | float | `0.0` to `1.0` | Yes | Structural exposure proxy (`null` when unverified) |
| `shelter_count` | integer | `>= 0` | Yes | Verified emergency shelter count (`null` if no official feed) |
| `hospital_count` | integer | `>= 0` | Yes | Verified hospital count (`null` if no official feed) |
| `vulnerability_index` | float | `0.0` to `1.0` | Yes | Composite baseline vulnerability indicator |
| `source` | string | Non-empty | No | Attribution source of coordinates/attributes |
| `is_synthetic` | boolean | `true` / `false` | No | Explicit marker for synthetic vs. real-world reference locations |

## 2. `data/historical_events.csv`
| Field | Type | Constraints / Unit | Nullable | Description |
|---|---|---|---|---|
| `event_id` | string | Unique primary key | No | Event record ID (e.g. `EVT-REAL-2019-FANI-PURI`) |
| `location_id` | string | Foreign key -> `locations.csv` | No | Affected location ID |
| `event_date` | date | `YYYY-MM-DD` | No | Onset or peak landfall/flood date |
| `event_type` | enum | `flood`, `cyclone`, `heatwave`, `landslide`, `extreme_rainfall`, `drought`, `thunderstorm`, `coastal_flooding`, `storm_surge`, `wildfire` | No | Hazard category |
| `severity` | enum | `low`, `moderate`, `high`, `critical` | No | Qualitative impact category |
| `severity_score` | float | `0.0` to `100.0` | No | Historical severity score (excluded from prospective ML features!) |
| `affected_population` | integer | `>= 0` | Yes | Documented affected population (`null` if unverified) |
| `damage_estimate` | float | INR Crore (or `null`) | Yes | Reported economic damage where verified (`null` if unavailable) |
| `duration_days` | integer | `>= 1` | Yes | Approximate event duration in days |
| `source` | string | Non-empty | No | Authoritative agency or synthetic generator name |
| `source_url` | string | Valid URL or `synthetic://...` | Yes | Reference documentation URL |
| `is_synthetic` | boolean | `true` / `false` | No | `false` for documented historical events; `true` for seeded synthetic events |
| `data_quality` | float | `0.0` to `1.0` | No | Record completeness & provenance quality score |

## 3. `data/weather_observations.csv`
| Field | Type | Constraints / Unit | Nullable | Description |
|---|---|---|---|---|
| `observation_id` | string | Unique primary key | No | Observation record ID |
| `location_id` | string | Foreign key -> `locations.csv` | No | Monitoring location ID |
| `observation_date` | date | `YYYY-MM-DD` | No | Observation date |
| `rainfall_mm` | float | `>= 0` mm | Yes | 24-hour accumulated precipitation |
| `rainfall_3day_mm` | float | `>= 0` mm | Yes | Trailing 3-day cumulative rainfall |
| `rainfall_7day_mm` | float | `>= 0` mm | Yes | Trailing 7-day cumulative rainfall |
| `wind_speed_kmh` | float | `>= 0` km/h | Yes | Sustained 10m wind speed |
| `wind_gust_kmh` | float | `>= 0` km/h | Yes | Peak wind gust |
| `temperature_c` | float | `-20` to `60` °C | Yes | Daily mean/peak temperature |
| `humidity_percent` | float | `0` to `100` % | Yes | Relative humidity |
| `atmospheric_pressure_hpa` | float | `850` to `1060` hPa | Yes | Mean sea-level atmospheric pressure |
| `river_water_level_m` | float | `>= 0` m | Yes | Local basin river stage gauge proxy |
| `soil_moisture` | float | `0.0` to `1.0` | Yes | Normalized surface soil saturation |
| `source` | string | Non-empty | No | Source (`NASA POWER`, `Synthetic Climatology Generator`, etc.) |
| `is_synthetic` | boolean | `true` / `false` | No | `false` for real satellite/station records; `true` for seeded synthetic observations |
| `data_quality` | float | `0.0` to `1.0` | No | Observation completeness score |
