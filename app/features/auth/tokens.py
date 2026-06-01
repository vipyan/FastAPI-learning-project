from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import anyio
import jwt
from fastapi import Response
from jwt import InvalidTokenError
from pwdlib import PasswordHash
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models.refresh_session import RefreshSession

REFRESH_COOKIE_NAME = "refreshToken"
ALGORITHM = "HS256"
REFRESH_TOKEN_BYTES = 32

_password_hash = PasswordHash.recommended()


async def hash_password(password: str) -> str:
    return await anyio.to_thread.run_sync(_password_hash.hash, password)


async def compare_password(password: str, password_hash: str) -> bool:
    return await anyio.to_thread.run_sync(_password_hash.verify, password, password_hash)


def _duration_seconds(value: str) -> int:
    value = value.strip().lower()
    if value.isdigit():
        return int(value)

    unit = value[-1]
    amount = int(value[:-1])
    multipliers = {"s": 1, "m": 60, "h": 60 * 60, "d": 24 * 60 * 60}
    if unit not in multipliers:
        raise ValueError("Unsupported token duration")
    return amount * multipliers[unit]


def sign_access_token(user_id: int) -> str:
    expires_at = datetime.now(UTC) + timedelta(
        seconds=_duration_seconds(settings.access_token_expires_in)
    )
    return jwt.encode(
        {"userId": user_id, "exp": expires_at},
        settings.jwt_secret,
        algorithm=ALGORITHM,
    )


def verify_access_token(token: str) -> int:
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    user_id = payload.get("userId")
    if not isinstance(user_id, int):
        raise InvalidTokenError("Invalid token payload")
    return user_id


def set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        max_age=settings.refresh_token_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        path="/v1/auth",
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        path="/v1/auth",
    )


def generate_refresh_token() -> str:
    return secrets.token_hex(REFRESH_TOKEN_BYTES)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def refresh_expires_at() -> datetime:
    return datetime.now(UTC) + timedelta(days=settings.refresh_token_days)


def _as_aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


async def create_refresh_session(
    db: AsyncSession,
    user_id: int,
) -> tuple[RefreshSession, str]:
    token = generate_refresh_token()
    session = RefreshSession(
        user_id=user_id,
        token_hash=hash_refresh_token(token),
        expires_at=refresh_expires_at(),
        revoked_at=None,
        replaced_by_session_id=None,
    )
    db.add(session)
    await db.flush()
    return session, token


async def find_refresh_session(db: AsyncSession, token: str) -> RefreshSession | None:
    result = await db.execute(
        select(RefreshSession).where(RefreshSession.token_hash == hash_refresh_token(token))
    )
    return result.scalar_one_or_none()


def is_refresh_session_expired(session: RefreshSession) -> bool:
    return _as_aware(session.expires_at) <= datetime.now(UTC)


async def revoke_refresh_session(
    session: RefreshSession,
    replaced_by_session_id: int | None = None,
) -> None:
    session.revoked_at = datetime.now(UTC)
    session.replaced_by_session_id = replaced_by_session_id


async def revoke_all_refresh_sessions_for_user(db: AsyncSession, user_id: int) -> None:
    await db.execute(
        update(RefreshSession)
        .where(
            RefreshSession.user_id == user_id,
            RefreshSession.revoked_at.is_(None),
            RefreshSession.expires_at > datetime.now(UTC),
        )
        .values(revoked_at=datetime.now(UTC))
    )
