from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError

from app.core.errors import TooManyRequestsError, UnauthorizedError
from app.core.middleware import client_key
from app.db.models.user import User
from app.db.session import DbSession
from app.features.auth.tokens import verify_access_token

bearer_scheme = HTTPBearer(auto_error=False)


async def auth_rate_limit(request: Request) -> None:
    limiter = getattr(request.app.state, "auth_rate_limiter", None)
    if limiter and not await limiter.allow(client_key(request)):
        raise TooManyRequestsError()


async def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Authentication required")

    try:
        user_id = verify_access_token(credentials.credentials)
    except InvalidTokenError as exc:
        raise UnauthorizedError("Invalid or expired token") from exc

    user = await db.get(User, user_id)
    if not user:
        raise UnauthorizedError("Invalid or expired token")

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
