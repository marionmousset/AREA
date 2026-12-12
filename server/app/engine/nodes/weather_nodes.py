from pydantic import BaseModel, Field

from app.connectors.weather import get_current_weather
from app.engine.node import ExecutionContext, Node, NodeKind, TriggerEvent


class TemperatureAbove(Node):
    type = "weather.temperature_above"
    kind = NodeKind.ACTION
    service = "weather"
    description = "Triggers when the temperature in a city goes above a threshold."

    class Params(BaseModel):
        city: str = Field(min_length=1, max_length=100, description="City name, e.g. Rennes")
        threshold: float = Field(description="Temperature in °C")

    outputs = ("city", "temperature")

    async def execute(self, params: Params, context: ExecutionContext) -> list[TriggerEvent]:
        """Un événement si la température dépasse le seuil, [] sinon.
        Au plus un déclenchement par ville et par jour : l'id contient la date du relevé,
        donc les relevés suivants de la même journée sont ignorés grâce à hook_events.
        """
        weather = await get_current_weather(params.city)

        if weather.temperature <= params.threshold:
            return []

        event_id = f"{weather.city}-{weather.time[:10]}"
        return [
            TriggerEvent(
                id=event_id,
                outputs={"city": weather.city, "temperature": weather.temperature},
            )
        ]
