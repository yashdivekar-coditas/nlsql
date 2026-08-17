"""
Auth dependencies used across every module:

    Depends(get_current_user)                          -> any authenticated user
    Depends(RBAC(allowed_roles=[RoleEnum.SUPER_ADMIN]))  -> role-gated route
"""

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from src.shared.constants import RoleEnum

from .exceptions import InvalidTokenError
from .schemas.auth import TokenPayload
from .services.jwt_service import JwtService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


async def get_current_user(token: str = Depends(oauth2_scheme)) -> TokenPayload:
    return JwtService().decode_access_token(token)


class RBAC:
    """Parameter-based dependency: instantiate with the roles allowed to
    call a given route, then use as `Depends(RBAC(allowed_roles=[...]))`.
    """

    def __init__(self, allowed_roles: list[RoleEnum]) -> None:
        self.allowed_roles = allowed_roles

    def __call__(self, user: TokenPayload = Depends(get_current_user)) -> TokenPayload:
        if user.role not in self.allowed_roles:
            raise InvalidTokenError()
        return user
