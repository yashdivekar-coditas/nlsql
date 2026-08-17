from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_db_session
from src.core.exceptions import ForbiddenError
from src.shared.constants import RoleEnum

from ..dependencies import RBAC, get_current_user
from ..schemas.user import (
    UserFilterSchema,
    UserRegister,
    UserResponse,
    UserRoleUpdate,
    UserUpdate,
)
from ..services.user_service import UserService

router = APIRouter(prefix="/users", tags=["User"])


def _service(_: AsyncSession = Depends(get_db_session)) -> UserService:
    return UserService()


@router.get(
    "/",
    response_model=list[UserResponse],
    summary="List Users",
    description="Retrieve a paginated list of users. Access is restricted to SUPER_ADMIN and ADMIN roles.",
    response_description="A list of registered users matching filters.",
)
async def list_users(
    filters: UserFilterSchema = Depends(),
    svc: UserService = Depends(_service),
    current_user=Depends(RBAC(allowed_roles=[RoleEnum.SUPER_ADMIN, RoleEnum.ADMIN])),
) -> list[UserResponse]:
    return await svc.list_users(filters)


@router.get(
    "/{id}",
    response_model=UserResponse,
    summary="Get User Details",
    description="Retrieve account profile details for a specific user ID. Restricted to account owner, ADMIN, or SUPER_ADMIN.",
    response_description="The matching user profile object.",
)
async def get_user(
    id: UUID,
    svc: UserService = Depends(_service),
    current_user=Depends(get_current_user),
) -> UserResponse:
    if (
        current_user.role not in [RoleEnum.SUPER_ADMIN, RoleEnum.ADMIN]
        and current_user.sub != id
    ):
        raise ForbiddenError("You are not authorized to view this user's details.")
    return await svc.get_user(id)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
    summary="Register New User Account",
    description="Public endpoint to create a new user account profile. Password is encrypted automatically on creation.",
    response_description="The newly registered user details.",
)
async def register_user(
    data: UserRegister, svc: UserService = Depends(_service)
) -> UserResponse:
    return await svc.register_user(data)


@router.patch(
    "/{id}",
    response_model=UserResponse,
    summary="Update User Account",
    description="Update user account profile information (email, name, password). Restricted to account owner, ADMIN, or SUPER_ADMIN.",
    response_description="The updated user details.",
)
async def update_user(
    id: UUID,
    data: UserUpdate,
    svc: UserService = Depends(_service),
    current_user=Depends(get_current_user),
) -> UserResponse:
    if (
        current_user.role not in [RoleEnum.SUPER_ADMIN, RoleEnum.ADMIN]
        and current_user.sub != id
    ):
        raise ForbiddenError("You are not authorized to update this user's details.")
    return await svc.update_user(id, data)


@router.patch(
    "/{id}/role",
    response_model=UserResponse,
    summary="Update User Role Assignment",
    description="Assign a new role to a user. Access is restricted to SUPER_ADMIN and ADMIN roles.",
    response_description="The user details with updated role designation.",
)
async def update_user_role(
    id: UUID,
    data: UserRoleUpdate,
    svc: UserService = Depends(_service),
    current_user=Depends(RBAC(allowed_roles=[RoleEnum.SUPER_ADMIN, RoleEnum.ADMIN])),
) -> UserResponse:
    return await svc.update_user_role(id, data.role)


@router.delete(
    "/{id}",
    status_code=204,
    summary="Delete User Account",
    description="Delete a user profile from the database. Restricted to SUPER_ADMIN role.",
    response_description="No content response.",
)
async def delete_user(
    id: UUID,
    svc: UserService = Depends(_service),
    current_user=Depends(RBAC(allowed_roles=[RoleEnum.SUPER_ADMIN])),
) -> None:
    await svc.delete_user(id)
