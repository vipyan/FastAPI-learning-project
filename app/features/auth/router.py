from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.errors import UnauthorizedError, error_response
from app.db.session import DbSession
from app.features.auth import service
from app.features.auth.dependencies import CurrentUser, auth_rate_limit
from app.features.auth.schemas import (
    AuthResponse,
    CredentialsIn,
    MeResponse,
    to_auth_response,
    to_safe_user,
)
from app.features.auth.tokens import REFRESH_COOKIE_NAME, clear_refresh_cookie, set_refresh_cookie
from app.schemas import DataEnvelope

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(auth_rate_limit)],
    response_model=DataEnvelope[AuthResponse],
)
async def register(
    payload: CredentialsIn,
    response: Response,
    db: DbSession,
) -> dict[str, AuthResponse]:
    result = await service.register(db, payload)
    set_refresh_cookie(response, result.refresh_token)
    return {"data": to_auth_response(result.user, result.access_token)}


@router.post(
    "/login",
    dependencies=[Depends(auth_rate_limit)],
    response_model=DataEnvelope[AuthResponse],
)
async def login(
    payload: CredentialsIn,
    response: Response,
    db: DbSession,
) -> dict[str, AuthResponse]:
    result = await service.login(db, payload)
    set_refresh_cookie(response, result.refresh_token)
    return {"data": to_auth_response(result.user, result.access_token)}


@router.post(
    "/refresh",
    dependencies=[Depends(auth_rate_limit)],
    response_model=DataEnvelope[AuthResponse],
)
async def refresh(
    request: Request,
    response: Response,
    db: DbSession,
) -> dict[str, AuthResponse] | Response:
    try:
        result = await service.refresh(db, request.cookies.get(REFRESH_COOKIE_NAME))
    except UnauthorizedError as exc:
        error = error_response(request, exc.status_code, exc.message)
        clear_refresh_cookie(error)
        return error

    set_refresh_cookie(response, result.refresh_token)
    return {"data": to_auth_response(result.user, result.access_token)}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(request: Request, db: DbSession) -> Response:
    await service.logout(db, request.cookies.get(REFRESH_COOKIE_NAME))
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_refresh_cookie(response)
    return response


@router.get("/me", response_model=DataEnvelope[MeResponse])
async def me(current_user: CurrentUser) -> dict[str, MeResponse]:
    return {"data": MeResponse(user=to_safe_user(current_user))}
