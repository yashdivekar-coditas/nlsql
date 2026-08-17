from src.core.exceptions import ConflictError, NotFoundError, UnauthorizedError


class AuthException(UnauthorizedError):
    pass


class InvalidCredentialsError(AuthException):
    def __init__(self) -> None:
        super().__init__("Incorrect email or password.")


class InvalidTokenError(AuthException):
    def __init__(self) -> None:
        super().__init__("Could not validate credentials.")


class TokenExpiredError(AuthException):
    def __init__(self) -> None:
        super().__init__("Token has expired.")


class UserNotFoundError(NotFoundError):
    def __init__(self, resource_id=None) -> None:
        super().__init__("User", resource_id)


class UserAlreadyExistsError(ConflictError):
    def __init__(self, detail: str = "Already exists.") -> None:
        super().__init__("User", detail)
