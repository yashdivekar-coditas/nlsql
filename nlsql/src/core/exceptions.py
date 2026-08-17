"""
Typed application exceptions.

Every raised exception in the codebase should be one of these (or a
module-level subclass of one of these — see
src/modules/<module>/exceptions.py for the convention). Routers never
need their own try/except: a single handler in main.py maps
`CustomException.status_code` -> HTTP response.

Usage:
    raise NotFoundError("User", user_id)
    raise ConflictError("User", "Email already registered.")
"""

from uuid import UUID


class CustomException(Exception):
    status_code: int = 500
    detail: str = "An unexpected error occurred."

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.__class__.detail
        super().__init__(self.detail)


class NotFoundError(CustomException):
    status_code = 404

    def __init__(self, resource: str, resource_id: UUID | str | None = None) -> None:
        id_part = f" (id={resource_id})" if resource_id is not None else ""
        super().__init__(f"{resource}{id_part} not found.")


class ConflictError(CustomException):
    status_code = 409

    def __init__(self, resource: str, detail: str = "Resource already exists.") -> None:
        super().__init__(f"{resource}: {detail}")


class UnauthorizedError(CustomException):
    status_code = 401
    detail = "Not authenticated."


class ForbiddenError(CustomException):
    status_code = 403
    detail = "Permission denied."


class BadRequestError(CustomException):
    status_code = 400

    def __init__(self, detail: str) -> None:
        super().__init__(detail)


class UnprocessableEntityError(CustomException):
    status_code = 422

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
