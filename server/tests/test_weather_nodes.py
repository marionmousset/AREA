import pytest
from pydantic import ValidationError

from app.connectors.weather import CurrentWeather
from app.engine.node import ExecutionContext, TriggerEvent
from app.engine.nodes import weather_nodes as weather_nodes
from app.engine.nodes.weather_nodes import TemperatureAbove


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


# la météo n'a pas d'OAuth : elle reçoit un token factice qu'elle ignore
CONTEXT = ExecutionContext(access_token="fake")


@pytest.mark.anyio
async def test_triggers_above_threshold(monkeypatch):
    """Au-dessus du seuil : un seul événement, avec toutes les clés de `outputs`."""
    fake_weather(monkeypatch, temperature=25.0)
    params = TemperatureAbove.validate({"city": "Rennes", "threshold": 20})

    events = await TemperatureAbove().execute(params, CONTEXT)

    # l'id contient la ville et la date du relevé (2026-12-11), sans l'heure
    assert events == [
        TriggerEvent(id="Rennes-2026-12-11", outputs={"city": "Rennes", "temperature": 25.0})
    ]
    assert set(events[0].outputs) == set(TemperatureAbove.outputs)


@pytest.mark.anyio
async def test_does_not_trigger_below_threshold(monkeypatch):
    """En dessous du seuil : liste vide, jamais None."""
    fake_weather(monkeypatch, temperature=15.0)
    params = TemperatureAbove.validate({"city": "Rennes", "threshold": 20})

    assert await TemperatureAbove().execute(params, CONTEXT) == []


def test_missing_params_are_rejected():
    with pytest.raises(ValidationError):
        TemperatureAbove.validate({"city": "Rennes"})
