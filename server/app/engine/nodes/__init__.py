from app.engine.node import Node
from app.engine.nodes.calendar_nodes import CalendarCreateEvent, CalendarEventCreated
from app.engine.nodes.gmail_nodes import GmailNewEmail, GmailSendEmail
from app.engine.nodes.weather_nodes import TemperatureAbove
from app.engine.registry import NodeRegistry

# Every node type the server knows. To add one: write its class, import it, add it here.
ALL_NODES: list[type[Node]] = [
    CalendarEventCreated,
    CalendarCreateEvent,
    GmailNewEmail,
    GmailSendEmail,
    TemperatureAbove,
]


def build_registry(nodes: list[type[Node]] = ALL_NODES) -> NodeRegistry:
    registry = NodeRegistry()
    for node in nodes:
        registry.register(node)
    return registry
