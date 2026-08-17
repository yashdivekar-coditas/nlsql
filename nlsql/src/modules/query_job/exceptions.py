from src.core.exceptions import ConflictError, NotFoundError


class QueryJobNotFoundError(NotFoundError):
    def __init__(self, resource_id=None) -> None:
        super().__init__("QueryJob", resource_id)


class QueryJobAlreadyExistsError(ConflictError):
    def __init__(self, detail: str = "Already exists.") -> None:
        super().__init__("QueryJob", detail)
