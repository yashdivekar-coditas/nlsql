from uuid import UUID

from src.shared.constants import RoleEnum
from src.shared.schemas.base import BaseSchema


class TokenSchema(BaseSchema):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseSchema):
    """Decoded JWT claims. `sub` is always the user's id."""

    sub: UUID
    name: str
    role: RoleEnum
    exp: int
