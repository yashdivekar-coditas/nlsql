"""
Auth HTTP router.

/token is intentionally left with a TODO: this codebase's convention
is that Auth owns token issuance, but User/Customer/whatever your first
identity module is called owns the actual account records. Generate
that module, wire its repository into AuthService (see
services/auth_service.py), then replace the stub body below.
"""

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.dependencies import get_db_session

from ..schemas.auth import TokenSchema
from ..services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])


def _service(_: AsyncSession = Depends(get_db_session)) -> AuthService:
    return AuthService()


@router.post(
    "/token",
    response_model=TokenSchema,
    summary="User Authentication Login",
    description="Authenticate user email and password credentials, returning a signed JWT access token if successful. Raises InvalidCredentialsError (401) on failure.",
    response_description="A TokenSchema containing the signed JWT access token.",
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    svc: AuthService = Depends(_service),
) -> TokenSchema:
    return await svc.authenticate(form_data.username, form_data.password)
