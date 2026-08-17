from src.core.exceptions import ConflictError, NotFoundError


class ConnectionNotFoundError(NotFoundError):
    def __init__(self, resource_id=None) -> None:
        super().__init__("Connection", resource_id)


class ConnectionAlreadyExistsError(ConflictError):
    def __init__(self, detail: str = "Already exists.") -> None:
        super().__init__("Connection", detail)
