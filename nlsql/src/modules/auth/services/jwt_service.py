"""
JwtService — pure token utility, no database access.

Encodes/decodes the standard claim set: `sub` (user id), `name`,
`role`, `exp`. Kept dependency-free from any domain module so it can be
imported by RBAC, by whichever module owns login, and by tests.
"""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt

from src.core.config import settings
from src.shared.constants import RoleEnum

from ..exceptions import InvalidTokenError, TokenExpiredError
from ..schemas.auth import TokenPayload


class JwtService:
    def create_access_token(self, user_id: UUID, name: str, role: RoleEnum) -> str:
        expire = datetime.now(UTC) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
        payload = {
            "sub": str(user_id),
            "name": name,
            "role": role.value if isinstance(role, RoleEnum) else role,
            "exp": expire,
        }
        return jwt.encode(
            payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM
        )

    def decode_access_token(self, token: str) -> TokenPayload:
        try:
            payload = jwt.decode(
                token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
            )
        except jwt.ExpiredSignatureError as exc:
            raise TokenExpiredError() from exc
        except jwt.PyJWTError as exc:
            raise InvalidTokenError() from exc

        return TokenPayload.model_validate(payload)
