from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, UnauthorizedError
from app.core.logging import logger
from app.db.models.user import User
from app.features.auth.schemas import CredentialsIn
from app.features.auth.tokens import (
    compare_password,
    create_refresh_session,
    find_refresh_session,
    hash_password,
    is_refresh_session_expired,
    revoke_all_refresh_sessions_for_user,
    revoke_refresh_session,
    sign_access_token,
)


@dataclass(frozen=True)
class AuthBundle:
    user: User
    access_token: str
    refresh_token: str


def _bundle(user: User, refresh_token: str) -> AuthBundle:
    return AuthBundle(
        user=user,
        access_token=sign_access_token(user.id),
        refresh_token=refresh_token,
    )


async def register(db: AsyncSession, credentials: CredentialsIn) -> AuthBundle:
    existing_user = await db.scalar(select(User).where(User.email == credentials.email))
    if existing_user:
        raise ConflictError("Email is already registered")

    user = User(email=credentials.email, password_hash=await hash_password(credentials.password))
    db.add(user)
    await db.flush()

    _, refresh_token = await create_refresh_session(db, user.id)
    await db.commit()
    await db.refresh(user)

    logger.info("user registered", extra={"userId": user.id})
    return _bundle(user, refresh_token)


async def login(db: AsyncSession, credentials: CredentialsIn) -> AuthBundle:
    user = await db.scalar(select(User).where(User.email == credentials.email))
    password_matches = (
        await compare_password(credentials.password, user.password_hash) if user else False
    )

    if not user or not password_matches:
        raise UnauthorizedError("Invalid email or password")

    _, refresh_token = await create_refresh_session(db, user.id)
    await db.commit()

    logger.info("user logged in", extra={"userId": user.id})
    return _bundle(user, refresh_token)


async def refresh(db: AsyncSession, refresh_token: str | None) -> AuthBundle:
    if not refresh_token:
        raise UnauthorizedError("Invalid refresh session")

    session = await find_refresh_session(db, refresh_token)
    if not session:
        raise UnauthorizedError("Invalid refresh session")

    if session.revoked_at:
        await revoke_all_refresh_sessions_for_user(db, session.user_id)
        await db.commit()
        logger.warning(
            "revoked refresh token reused",
            extra={"userId": session.user_id, "sessionId": session.id},
        )
        raise UnauthorizedError("Invalid refresh session")

    if is_refresh_session_expired(session):
        await revoke_refresh_session(session)
        await db.commit()
        raise UnauthorizedError("Refresh session expired")

    user = await db.get(User, session.user_id)
    if not user:
        await revoke_refresh_session(session)
        await db.commit()
        raise UnauthorizedError("Invalid refresh session")

    replacement, replacement_token = await create_refresh_session(db, user.id)
    await revoke_refresh_session(session, replacement.id)
    await db.commit()

    return _bundle(user, replacement_token)


async def logout(db: AsyncSession, refresh_token: str | None) -> None:
    if refresh_token:
        session = await find_refresh_session(db, refresh_token)
        if session and not session.revoked_at:
            await revoke_refresh_session(session)
            await db.commit()
