from uuid import UUID

from pwdlib import PasswordHash

from src.modules.auth.exceptions import UserAlreadyExistsError, UserNotFoundError
from src.shared.constants import RoleEnum

from ..repositories.user import UserRepository
from ..schemas.user import UserFilterSchema, UserRegister, UserResponse, UserUpdate

_password_hasher = PasswordHash.recommended()


class UserService:
    def __init__(self) -> None:
        self.repo = UserRepository()

    async def list_users(
        self, filters: UserFilterSchema | None = None
    ) -> list[UserResponse]:
        return await self.repo.get_all_records(filters)

    async def get_user(self, user_id: UUID) -> UserResponse:
        try:
            return await self.repo.get_record_by_id(user_id)
        except Exception:
            raise UserNotFoundError(user_id)

    async def register_user(self, data: UserRegister) -> UserResponse:
        existing = await self.repo.get_by_email(data.email)
        if existing:
            raise UserAlreadyExistsError(
                f"User with email {data.email} already exists."
            )

        hashed = _password_hasher.hash(data.password)
        return await self.repo.create_user_record(
            data.name, data.email, hashed, RoleEnum.USER
        )

    async def update_user(self, user_id: UUID, data: UserUpdate) -> UserResponse:
        await self.get_user(user_id)
        return await self.repo.update_user_record(user_id, name=data.name, role=None)

    async def update_user_role(self, user_id: UUID, role: RoleEnum) -> UserResponse:
        await self.get_user(user_id)
        return await self.repo.update_user_record(user_id, name=None, role=role)

    async def delete_user(self, user_id: UUID) -> UUID:
        try:
            return await self.repo.remove_record(user_id)
        except Exception:
            raise UserNotFoundError(user_id)
