DEFAULT_TIMEOUT: float = 10.0


class ConnectorError(Exception):
    """Basic error form all connectors"""

    def __init__(self, service: str, message: str) -> None:
        self.service = service
        self.message = message
        super().__init__(f"[{service}] {message}")


class ConnectorNotFound(ConnectorError):
    """Ressources not found (unknow city, Non-existent deposit, ... )."""
