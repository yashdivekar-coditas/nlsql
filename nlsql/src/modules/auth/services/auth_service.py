from typing import Protocol, runtime_checkable

from pwdlib import PasswordHash

from ..exceptions import InvalidCredentialsError
from ..repositories.user import UserRepository
from ..schemas.auth import TokenSchema
from .jwt_service import JwtService

_password_hasher = PasswordHash.recommended()


@runtime_checkable
class UserLookup(Protocol):
    async def get_by_email(self, email: str): ...


class AuthService:
    def __init__(self, user_lookup: UserLookup | None = None) -> None:
        self.user_lookup = user_lookup or UserRepository()
        self.jwt_service = JwtService()

    @staticmethod
    def hash_password(plain_password: str) -> str:
        return _password_hasher.hash(plain_password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return _password_hasher.verify(plain_password, hashed_password)

    async def authenticate(self, email: str, password: str) -> TokenSchema:
        user = await self.user_lookup.get_by_email(email)
        if user is None or not self.verify_password(password, user.hashed_password):
            raise InvalidCredentialsError()

        access_token = self.jwt_service.create_access_token(
            user_id=user.id, name=user.name, role=user.role
        )
        return TokenSchema(access_token=access_token)
