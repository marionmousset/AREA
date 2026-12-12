import logging
from typing import Any

import httpx
from pydantic import BaseModel, ValidationError

from app.connectors.base import DEFAULT_TIMEOUT, ConnectorError, ConnectorNotFound

SERVICE = "weather"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

log = logging.getLogger(__name__)


class Location(BaseModel):
    name: str
    country: str | None = None
    latitude: float
    longitude: float


class CurrentWeather(BaseModel):
    city: str
    time: str
    temperature: float
    wind_speed: float
    weather_code: int
    condition: str


class DailyForecast(BaseModel):
    date: str
    temp_min: float
    temp_max: float
    precipitation_sum: float
    precipitation_probability: int | None


def describe_weather_code(code: int) -> str:
    """WMO weather code -> short label."""
    if code == 0:
        return "clear sky"
    if code <= 3:
        return "cloudy"
    if code in (45, 48):
        return "fog"
    if 51 <= code <= 67:
        return "rain"
    if 71 <= code <= 77:
        return "snow"
    if 80 <= code <= 82:
        return "rain showers"
    if code in (85, 86):
        return "snow showers"
    if 95 <= code <= 99:
        return "thunderstorm"
    return "unknown"


_geocode_cache: dict[str, Location] = {}


def _make_client() -> httpx.AsyncClient:
    """Isolated so tests can swap in an httpx.MockTransport."""
    return httpx.AsyncClient(timeout=DEFAULT_TIMEOUT)


async def _get_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
    try:
        async with _make_client() as client:
            response = await client.get(url, params=params)
    except httpx.TimeoutException:
        raise ConnectorError(SERVICE, "Open-Meteo did not answer in time") from None
    except httpx.HTTPError:
        raise ConnectorError(SERVICE, "Open-Meteo is unreachable") from None

    if response.status_code == 400:
        try:
            reason = response.json().get("reason", "invalid request")
        except ValueError:
            reason = "invalid request"
        raise ConnectorError(SERVICE, f"Request rejected: {reason}")
    if response.is_error:
        log.warning("Open-Meteo answered HTTP %s", response.status_code)
        raise ConnectorError(SERVICE, "Open-Meteo is unavailable")

    try:
        return response.json()
    except ValueError:
        raise ConnectorError(SERVICE, "Unexpected response from Open-Meteo") from None


async def geocode(city: str) -> Location:
    key = city.strip().lower()
    if not key:
        raise ConnectorNotFound(SERVICE, "City is empty")
    if key in _geocode_cache:
        return _geocode_cache[key]

    data = await _get_json(GEOCODING_URL, {"name": city.strip(), "count": 1, "language": "fr"})
    results = data.get("results") or []
    if not results:
        raise ConnectorNotFound(SERVICE, f"Unknown city: {city}")

    try:
        location = Location.model_validate(results[0])
    except ValidationError:
        raise ConnectorError(SERVICE, "Unexpected response from Open-Meteo") from None

    _geocode_cache[key] = location
    return location


async def get_current_weather(city: str) -> CurrentWeather:
    location = await geocode(city)
    data = await _get_json(
        FORECAST_URL,
        {
            "latitude": location.latitude,
            "longitude": location.longitude,
            "current": "temperature_2m,weather_code,wind_speed_10m",
            "timezone": "auto",
        },
    )
    try:
        current = data["current"]
        code = int(current["weather_code"])
        return CurrentWeather(
            city=location.name,
            time=current["time"],
            temperature=current["temperature_2m"],
            wind_speed=current["wind_speed_10m"],
            weather_code=code,
            condition=describe_weather_code(code),
        )
    except (KeyError, TypeError, ValueError, ValidationError):
        raise ConnectorError(SERVICE, "Unexpected response from Open-Meteo") from None


async def get_forecast(city: str, days: int = 2) -> list[DailyForecast]:
    if not 1 <= days <= 16:
        raise ConnectorError(SERVICE, "days must be between 1 and 16")

    location = await geocode(city)
    data = await _get_json(
        FORECAST_URL,
        {
            "latitude": location.latitude,
            "longitude": location.longitude,
            "daily": "temperature_2m_min,temperature_2m_max,"
            "precipitation_sum,precipitation_probability_max",
            "timezone": "auto",
            "forecast_days": days,
        },
    )
    try:
        daily = data["daily"]
        return [
            DailyForecast(
                date=date,
                temp_min=t_min,
                temp_max=t_max,
                precipitation_sum=rain,
                precipitation_probability=proba,
            )
            for date, t_min, t_max, rain, proba in zip(
                daily["time"],
                daily["temperature_2m_min"],
                daily["temperature_2m_max"],
                daily["precipitation_sum"],
                daily["precipitation_probability_max"],
                strict=True,
            )
        ]
    except (KeyError, TypeError, ValueError, ValidationError):
        raise ConnectorError(SERVICE, "Unexpected response from Open-Meteo") from None
