"""External weather and historical environmental provider adapters with resilient fallbacks."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

import httpx

from app.core.cache import cache
from app.core.config import get_settings


class OpenMeteoAdapter:
    """Adapter for Open-Meteo Forecast & GloFAS Flood APIs (CC BY 4.0)."""

    ATTRIBUTION = "Weather & Flood Forecast via Open-Meteo (CC BY 4.0) — https://open-meteo.com"

    async def get_forecast_and_current(self, latitude: float, longitude: float) -> dict[str, Any]:
        settings = get_settings()
        cache_key = f"open_meteo:{latitude:.3f}:{longitude:.3f}"
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,relative_humidity_2m,precipitation,surface_pressure,wind_speed_10m,wind_gusts_10m",
            "daily": "temperature_2m_max,precipitation_sum,wind_speed_10m_max,wind_gusts_10m_max",
            "forecast_days": 7,
            "timezone": "auto",
        }
        try:
            async with httpx.AsyncClient(timeout=settings.EXTERNAL_API_TIMEOUT_SECONDS) as client:
                resp = await client.get(f"{settings.OPEN_METEO_BASE_URL}/forecast", params=params)
                resp.raise_for_status()
                data = resp.json()

                # Also query GloFAS river discharge proxy (non-fatal if unavailable)
                flood_discharge = None
                try:
                    f_resp = await client.get(
                        f"{settings.OPEN_METEO_FLOOD_URL}/flood",
                        params={"latitude": latitude, "longitude": longitude, "daily": "river_discharge", "forecast_days": 7},
                    )
                    if f_resp.status_code == 200:
                        flood_discharge = f_resp.json().get("daily", {})
                except Exception:
                    flood_discharge = None

            payload = {
                "status": "available",
                "provider": "Open-Meteo",
                "attribution": self.ATTRIBUTION,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "is_forecast": True,
                "current": data.get("current", {}),
                "daily": data.get("daily", {}),
                "river_discharge_forecast": flood_discharge,
                "error": None,
            }
            cache.set(cache_key, payload, ttl_seconds=900)
            return payload
        except Exception as exc:
            return {
                "status": "unavailable",
                "provider": "Open-Meteo",
                "attribution": self.ATTRIBUTION,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "is_forecast": True,
                "current": None,
                "daily": None,
                "river_discharge_forecast": None,
                "error": f"Live Open-Meteo feed unreachable ({type(exc).__name__}). Historical local dataset remains available.",
            }


class NasaPowerAdapter:
    """Adapter for NASA POWER Daily Point API (public domain environmental archive)."""

    ATTRIBUTION = "NASA POWER Project Daily Meteorological Archive — https://power.larc.nasa.gov"

    async def get_recent_daily_observations(
        self,
        latitude: float,
        longitude: float,
        days: int = 14,
    ) -> dict[str, Any]:
        settings = get_settings()
        cache_key = f"nasa_power:{latitude:.3f}:{longitude:.3f}:{days}"
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        end_dt = date.today() - timedelta(days=2)
        start_dt = end_dt - timedelta(days=days)
        params = {
            "parameters": "T2M,PRECTOTCORR,WS10M,RH2M,PS",
            "community": "RE",
            "longitude": longitude,
            "latitude": latitude,
            "start": start_dt.strftime("%Y%m%d"),
            "end": end_dt.strftime("%Y%m%d"),
            "format": "JSON",
        }
        try:
            async with httpx.AsyncClient(timeout=settings.EXTERNAL_API_TIMEOUT_SECONDS) as client:
                resp = await client.get(f"{settings.NASA_POWER_BASE_URL}/daily/point", params=params)
                resp.raise_for_status()
                raw = resp.json()
            param_block = raw.get("properties", {}).get("parameter", {})
            dates = sorted(param_block.get("T2M", {}).keys())
            records = []
            for d in dates:
                def _clean(val: Any) -> float | None:
                    if val is None or val <= -900:
                        return None
                    return round(float(val), 2)

                records.append(
                    {
                        "date": f"{d[:4]}-{d[4:6]}-{d[6:8]}",
                        "temperature_c": _clean(param_block.get("T2M", {}).get(d)),
                        "rainfall_mm": _clean(param_block.get("PRECTOTCORR", {}).get(d)),
                        "wind_speed_kmh": (
                            round(_clean(param_block.get("WS10M", {}).get(d)) * 3.6, 1)
                            if _clean(param_block.get("WS10M", {}).get(d)) is not None
                            else None
                        ),
                        "humidity_percent": _clean(param_block.get("RH2M", {}).get(d)),
                        "surface_pressure_hpa": (
                            round(_clean(param_block.get("PS", {}).get(d)) * 10.0, 1)
                            if _clean(param_block.get("PS", {}).get(d)) is not None
                            else None
                        ),
                    }
                )
            payload = {
                "status": "available",
                "provider": "NASA POWER",
                "attribution": self.ATTRIBUTION,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "records": records,
                "error": None,
            }
            cache.set(cache_key, payload, ttl_seconds=3600)
            return payload
        except Exception as exc:
            return {
                "status": "unavailable",
                "provider": "NASA POWER",
                "attribution": self.ATTRIBUTION,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "records": [],
                "error": f"NASA POWER API unreachable ({type(exc).__name__}).",
            }


open_meteo_adapter = OpenMeteoAdapter()
nasa_power_adapter = NasaPowerAdapter()
