from uuid import UUID

from sqlalchemy import select

from src.shared.constants import RoleEnum
from src.shared.repositories.base import BaseRepository

from ..models.user import User
from ..schemas.user import UserRegister, UserResponse


class UserRepository(BaseRepository[User, UserResponse, UserRegister]):
    def __init__(self) -> None:
        super().__init__(User, UserResponse, UserRegister)

    async def get_by_email(self, email: str) -> User | None:
        session = self._get_session()
        stmt = select(User).where(User.email == email, User.deleted_at.is_(None))
        return (await session.execute(stmt)).scalars().first()

    async def create_user_record(
        self, name: str, email: str, hashed_password: str, role: RoleEnum
    ) -> UserResponse:
        session = self._get_session()
        db_user = User(
            name=name, email=email, hashed_password=hashed_password, role=role
        )
        session.add(db_user)
        await session.flush()
        await session.refresh(db_user)
        return UserResponse.model_validate(db_user)

    async def update_user_record(
        self,
        user_id: UUID,
        name: str | None,
        role: RoleEnum | None,
        hashed_password: str | None = None,
    ) -> UserResponse:
        session = self._get_session()
        from src.modules.auth.exceptions import UserNotFoundError

        db_user = await session.get(User, user_id)
        if not db_user or db_user.deleted_at is not None:
            raise UserNotFoundError(user_id)

        if name is not None:
            db_user.name = name
        if role is not None:
            db_user.role = role
        if hashed_password is not None:
            db_user.hashed_password = hashed_password

        await session.flush()
        await session.refresh(db_user)
        return UserResponse.model_validate(db_user)
