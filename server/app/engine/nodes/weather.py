from typing import Any

from pydantic import BaseModel, Field

from app.connectors.weather import get_current_weather
from app.engine.node import Node, NodeKind


class TemperatureAbove(Node):
    type = "weather.temperature_above"
    kind = NodeKind.ACTION
    service = "weather"
    description = "Triggers when the temperature in a city goes above a threshold."

    class Params(BaseModel):
        city: str = Field(min_length=1, max_length=100, description="City name, e.g. Rennes")
        threshold: float = Field(description="Temperature in °C")

    outputs = ("city", "temperature")

    async def execute(self, params: Params, context: dict[str, Any]) -> dict[str, Any] | None:
        weather = await get_current_weather(params.city)
        if weather.temperature <= params.threshold:
            return None  # not triggered
        return {"city": weather.city, "temperature": weather.temperature}
