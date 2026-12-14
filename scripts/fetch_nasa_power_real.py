"""Fetch real daily meteorological observations from NASA POWER for documented real disasters."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import httpx
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"


def _surface_to_sea_level_hpa(ps_hpa: float | None, temp_c: float | None, elev_m: float | None) -> float | None:
    if ps_hpa is None:
        return None
    h = max(0.0, float(elev_m or 0.0))
    if h < 10.0:
        return round(ps_hpa, 1)
    t_k = (float(temp_c) if temp_c is not None else 24.0) + 273.15
    denom = max(t_k + 0.0065 * h, 200.0)
    mslp = ps_hpa * ((1.0 - (0.0065 * h) / denom) ** -5.257)
    return round(float(mslp), 1)


def fetch_nasa_window(lat: float, lon: float, center_dt: date, elev_m: float | None = None) -> list[dict[str, Any]]:
    start_dt = center_dt - timedelta(days=7)
    end_dt = center_dt + timedelta(days=1)
    url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    params = {
        "parameters": "T2M,PRECTOTCORR,WS10M,RH2M,PS",
        "community": "RE",
        "longitude": round(lon, 4),
        "latitude": round(lat, 4),
        "start": start_dt.strftime("%Y%m%d"),
        "end": end_dt.strftime("%Y%m%d"),
        "format": "JSON",
    }
    resp = httpx.get(url, params=params, timeout=15.0)
    resp.raise_for_status()
    param_block = resp.json().get("properties", {}).get("parameter", {})
    dates = sorted(param_block.get("T2M", {}).keys())

    def _clean(val: Any) -> float | None:
        if val is None or float(val) <= -900:
            return None
        return float(val)

    daily: list[dict[str, Any]] = []
    for d in dates:
        p_mm = _clean(param_block.get("PRECTOTCORR", {}).get(d))
        ws_ms = _clean(param_block.get("WS10M", {}).get(d))
        ps_kpa = _clean(param_block.get("PS", {}).get(d))
        temp_c = _clean(param_block.get("T2M", {}).get(d))
        rh = _clean(param_block.get("RH2M", {}).get(d))
        mslp = _surface_to_sea_level_hpa(ps_kpa * 10.0 if ps_kpa is not None else None, temp_c, elev_m)
        daily.append(
            {
                "date": f"{d[:4]}-{d[4:6]}-{d[6:8]}",
                "rainfall_mm": round(p_mm, 2) if p_mm is not None else None,
                "wind_speed_kmh": round(ws_ms * 3.6, 1) if ws_ms is not None else None,
                "temperature_c": round(temp_c, 1) if temp_c is not None else None,
                "humidity_percent": round(rh, 1) if rh is not None else None,
                "atmospheric_pressure_hpa": mslp,
            }
        )

    # Compute rolling 3-day and 7-day cumulative rainfall
    for i, row in enumerate(daily):
        w3 = [daily[j]["rainfall_mm"] for j in range(max(0, i - 2), i + 1) if daily[j]["rainfall_mm"] is not None]
        w7 = [daily[j]["rainfall_mm"] for j in range(max(0, i - 6), i + 1) if daily[j]["rainfall_mm"] is not None]
        row["rainfall_3day_mm"] = round(sum(w3), 1) if w3 else None
        row["rainfall_7day_mm"] = round(sum(w7), 1) if w7 else None
    return daily


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    locations = pd.read_csv(DATA_DIR / "locations.csv").set_index("location_id").to_dict(orient="index")
    events = pd.read_csv(DATA_DIR / "historical_events.csv")
    real_events = events[~events["is_synthetic"].astype(bool)].to_dict(orient="records")

    archive: dict[str, list[dict[str, Any]]] = {}
    for ev in real_events:
        lid = ev["location_id"]
        loc = locations[lid]
        ev_dt = date.fromisoformat(ev["event_date"])
        try:
            series = fetch_nasa_window(loc["latitude"], loc["longitude"], ev_dt, elev_m=loc.get("elevation_m"))
            archive[ev["event_id"]] = [
                {**r, "location_id": lid, "event_id": ev["event_id"]}
                for r in series
                if r["date"] >= (ev_dt - timedelta(days=2)).isoformat()
            ]
            print(f"Fetched NASA POWER for {ev['event_id']} ({len(archive[ev['event_id']])} days)")
        except Exception as exc:
            print(f"Skipped {ev['event_id']}: {exc}")

    out_path = RAW_DIR / "nasa_power_real_events.json"
    out_path.write_text(json.dumps(archive, indent=2), encoding="utf-8")
    print(f"Saved {len(archive)} real-event NASA POWER windows to {out_path}")


if __name__ == "__main__":
    main()
