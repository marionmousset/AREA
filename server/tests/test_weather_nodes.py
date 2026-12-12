import pytest
from pydantic import ValidationError

from app.connectors.weather import CurrentWeather
from app.engine.nodes import weather as weather_nodes
from app.engine.nodes.weather import TemperatureAbove


@pytest.fixture
def anyio_backend():
    return "asyncio"


def fake_weather(monkeypatch, temperature: float) -> None:
    async def fake_get_current_weather(city: str) -> CurrentWeather:
        return CurrentWeather(
            city="Rennes",
            time="2026-12-11T22:00",
            temperature=temperature,
            wind_speed=10.0,
            weather_code=0,
            condition="clear sky",
        )

    monkeypatch.setattr(weather_nodes, "get_current_weather", fake_get_current_weather)


@pytest.mark.anyio
async def test_triggers_above_threshold(monkeypatch):
    fake_weather(monkeypatch, temperature=25.0)
    params = TemperatureAbove.validate({"city": "Rennes", "threshold": 20})

    result = await TemperatureAbove().execute(params, {})

    assert result == {"city": "Rennes", "temperature": 25.0}
    assert set(result) == set(TemperatureAbove.outputs)


@pytest.mark.anyio
async def test_does_not_trigger_below_threshold(monkeypatch):
    fake_weather(monkeypatch, temperature=15.0)
    params = TemperatureAbove.validate({"city": "Rennes", "threshold": 20})

    assert await TemperatureAbove().execute(params, {}) is None


def test_missing_params_are_rejected():
    with pytest.raises(ValidationError):
        TemperatureAbove.validate({"city": "Rennes"})
