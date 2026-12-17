"""Open-Meteo live weather & geocoding service with caching and honest error reporting."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple
import httpx

from app.core.config import get_settings


class WeatherUnavailableError(RuntimeError):
    """Raised when live weather data cannot be retrieved."""


# Simple in-memory TTL cache keyed by rounded coordinates
_WEATHER_CACHE: Dict[Tuple[float, float], Tuple[datetime, Dict[str, Any]]] = {}

WMO_WEATHER_CODES: Dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
}


async def geocode_location(location_query: str) -> Tuple[float, float, str]:
    """Resolve a city/district/state query to latitude, longitude, and display name."""
    settings = get_settings()
    url = f"{settings.OPEN_METEO_GEOCODING_URL}/search"
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(
                url,
                params={"name": location_query, "count": 1, "language": "en", "format": "json"},
            )
            resp.raise_for_status()
            data = resp.json()
    except Exception as exc:
        raise WeatherUnavailableError(f"Unable to reach geocoding service: {exc}") from exc

    results = data.get("results") or []
    if not results:
        raise WeatherUnavailableError(f"Could not locate coordinates for '{location_query}'.")

    top = results[0]
    parts = [p for p in [top.get("name"), top.get("admin1"), top.get("country")] if p]
    return float(top["latitude"]), float(top["longitude"]), ", ".join(parts)


async def fetch_weather(
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    location: Optional[str] = None,
) -> Dict[str, Any]:
    """Fetch current weather and 5-day forecast from Open-Meteo."""
    settings = get_settings()
    resolved_name = location or "Selected Location"

    if latitude is None or longitude is None:
        query = (location or "Hyderabad, Telangana").strip()
        latitude, longitude, resolved_name = await geocode_location(query)

    cache_key = (round(latitude, 2), round(longitude, 2))
    now = datetime.now(timezone.utc)
    cached = _WEATHER_CACHE.get(cache_key)
    if cached and (now - cached[0]) < timedelta(minutes=settings.WEATHER_CACHE_MINUTES):
        return {**cached[1], "location_name": resolved_name}

    url = f"{settings.OPEN_METEO_BASE_URL}/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum",
        "forecast_days": 5,
        "timezone": "auto",
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
    except Exception as exc:
        raise WeatherUnavailableError(
            "Live weather service is currently unreachable. Please check your internet connection."
        ) from exc

    current = data.get("current", {})
    daily = data.get("daily", {})

    daily_forecast = []
    dates = daily.get("time", [])
    t_max = daily.get("temperature_2m_max", [])
    t_min = daily.get("temperature_2m_min", [])
    rain = daily.get("precipitation_sum", [])
    codes = daily.get("weather_code", [])

    for idx, day_str in enumerate(dates):
        code = int(codes[idx]) if idx < len(codes) and codes[idx] is not None else 0
        daily_forecast.append(
            {
                "date": day_str,
                "temp_max_c": t_max[idx] if idx < len(t_max) else None,
                "temp_min_c": t_min[idx] if idx < len(t_min) else None,
                "precipitation_mm": rain[idx] if idx < len(rain) else None,
                "condition": WMO_WEATHER_CODES.get(code, "Mixed conditions"),
            }
        )

    current_code = int(current.get("weather_code") or 0)
    next_24h_rain = daily_forecast[0]["precipitation_mm"] if daily_forecast else None

    result = {
        "available": True,
        "source": "Open-Meteo",
        "location_name": resolved_name,
        "latitude": round(latitude, 4),
        "longitude": round(longitude, 4),
        "current": {
            "temperature_c": current.get("temperature_2m"),
            "humidity_pct": current.get("relative_humidity_2m"),
            "precipitation_mm": current.get("precipitation"),
            "wind_speed_kmh": current.get("wind_speed_10m"),
            "condition": WMO_WEATHER_CODES.get(current_code, "Mixed conditions"),
            "rain_forecast_24h_mm": next_24h_rain,
        },
        "forecast": daily_forecast,
        "last_updated": now.isoformat(),
    }
    _WEATHER_CACHE[cache_key] = (now, result)
    return result
