import httpx
import pytest

from app.connectors import weather
from app.connectors.base import ConnectorError, ConnectorNotFound

GEOCODING = {
    "results": [{"name": "Rennes", "country": "France", "latitude": 48.11, "longitude": -1.68}]
}
CURRENT = {
    "current": {
        "time": "2026-12-11T22:00",
        "temperature_2m": 7.5,
        "wind_speed_10m": 12.0,
        "weather_code": 61,
    }
}
DAILY = {
    "daily": {
        "time": ["2026-12-11", "2026-12-12"],
        "temperature_2m_min": [3.0, 4.0],
        "temperature_2m_max": [9.0, 10.0],
        "precipitation_sum": [0.0, 5.2],
        "precipitation_probability_max": [10, 80],
    }
}


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def clear_geocode_cache():
    weather._geocode_cache.clear()


def mock_open_meteo(monkeypatch, handler):
    """Every request of the connector goes to `handler` instead of the network."""
    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(weather, "_make_client", lambda: httpx.AsyncClient(transport=transport))


def open_meteo(forecast_body):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "geocoding-api.open-meteo.com":
            return httpx.Response(200, json=GEOCODING)
        return httpx.Response(200, json=forecast_body)

    return handler


@pytest.mark.anyio
async def test_current_weather_is_parsed(monkeypatch):
    mock_open_meteo(monkeypatch, open_meteo(CURRENT))

    result = await weather.get_current_weather("rennes")

    assert result.city == "Rennes"
    assert result.temperature == 7.5
    assert result.condition == "rain"


@pytest.mark.anyio
async def test_forecast_has_one_entry_per_day(monkeypatch):
    mock_open_meteo(monkeypatch, open_meteo(DAILY))

    days = await weather.get_forecast("Rennes", days=2)

    assert [d.date for d in days] == ["2026-12-11", "2026-12-12"]
    assert days[1].precipitation_sum == 5.2


@pytest.mark.anyio
async def test_unknown_city_raises_not_found(monkeypatch):
    mock_open_meteo(monkeypatch, lambda request: httpx.Response(200, json={}))

    with pytest.raises(ConnectorNotFound):
        await weather.geocode("Rennnnnes")


@pytest.mark.anyio
async def test_server_error_is_not_a_not_found(monkeypatch):
    mock_open_meteo(monkeypatch, lambda request: httpx.Response(500))

    with pytest.raises(ConnectorError) as error:
        await weather.geocode("Rennes")
    assert not isinstance(error.value, ConnectorNotFound)


@pytest.mark.anyio
async def test_timeout_becomes_connector_error(monkeypatch):
    def handler(request):
        raise httpx.ReadTimeout("too slow", request=request)

    mock_open_meteo(monkeypatch, handler)

    with pytest.raises(ConnectorError):
        await weather.geocode("Rennes")


@pytest.mark.anyio
async def test_geocoding_is_cached(monkeypatch):
    calls = []

    def handler(request):
        calls.append(request.url.host)
        return open_meteo(CURRENT)(request)

    mock_open_meteo(monkeypatch, handler)

    await weather.get_current_weather("Rennes")
    await weather.get_current_weather("Rennes")

    assert calls.count("geocoding-api.open-meteo.com") == 1
