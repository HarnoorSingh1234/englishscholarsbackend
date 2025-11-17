"""Service helpers for issuing authentication tokens."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import jwt
from config import get_settings
from fastapi import HTTPException, status
from models import User
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)
settings = get_settings()

try:
    from workos import WorkOSClient
    from workos.exceptions import AuthenticationException

    if settings.workos_api_key and settings.workos_client_id:
        _workos_client: Optional[WorkOSClient] = WorkOSClient(
            api_key=settings.workos_api_key,
            client_id=settings.workos_client_id
        )
    else:
        logger.warning("WorkOS credentials are not fully configured")
        _workos_client = None
except (ImportError, ValueError) as exc:  # pragma: no cover - import guard
    logger.error("WorkOS client initialization failed: %s", exc)
    _workos_client = None
    AuthenticationException = Exception  # type: ignore[assignment]


async def create_user_with_password(
    db: AsyncSession,
    *,
    email: str,
    password: str,
    username: Optional[str] = None,
) -> User:
    """Create a new user in WorkOS and sync to local database."""

    if _workos_client is None:
        logger.error("WorkOS client is unavailable during signup")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication provider is not configured",
        )

    try:
        # Create user in WorkOS
        workos_user = _workos_client.user_management.create_user(
            {
                "email": email,
                "password": password,
                "first_name": username,
                "email_verified": True,  # Skip email verification
            }
        )

        # Extract WorkOS user ID
        if isinstance(workos_user, dict):
            workos_id = workos_user.get("id")
            workos_email = workos_user.get("email")
        else:
            workos_id = getattr(workos_user, "id", None)
            workos_email = getattr(workos_user, "email", None)

        if not workos_id:
            raise ValueError("WorkOS user creation response missing id")

        # Create local database user
        db_user = User(
            workos_id=workos_id,
            email=workos_email or email,
            display_name=username,
            role="user",
        )
        db.add(db_user)
        await db.commit()
        await db.refresh(db_user)

        logger.info("Created new user %s with email %s", workos_id, email)
        return db_user

    except Exception as exc:
        await db.rollback()
        logger.exception("Failed to create user with email %s", email)
        error_str = str(exc).lower()
        if any(keyword in error_str for keyword in ["already exists", "duplicate", "email_not_available", "not available"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists",
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create user account",
        ) from exc


async def authenticate_user_with_password(
    db: AsyncSession,
    *,
    email: str,
    password: str,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> User:
    """Authenticate the user with WorkOS then validate the local account."""

    if _workos_client is None:
        logger.error("WorkOS client is unavailable during authentication")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication provider is not configured",
        )

    try:
        auth_response = _workos_client.user_management.authenticate_with_password(
            email=email,
            password=password,
            ip_address=ip_address,
            user_agent=user_agent,
        )
    except AuthenticationException as exc:
        logger.warning(
            "WorkOS password authentication failed for email=%s code=%s",
            email,
            getattr(exc, "code", "unknown"),
        )
        if getattr(exc, "code", None) == "email_verification_required":
            message = (
                exc.message
                or "Email verification required. Check your email for the 6-digit code."
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "email_verification_required",
                    "message": message,
                    "pending_authentication_token": exc.pending_authentication_token,
                },
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected WorkOS authentication failure for email=%s", email)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to authenticate with identity provider",
        ) from exc

    return await _resolve_authenticated_user(db, auth_response, fallback_email=email)


async def _load_local_user(
    db: AsyncSession, *, workos_user_id: Optional[str], email: Optional[str]
) -> Optional[User]:
    """Return a local user for the given identifiers if one exists."""

    if workos_user_id:
        stmt = select(User).where(User.workos_id == workos_user_id).limit(1)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        if user:
            return user

    if email:
        stmt = select(User).where(User.email == email).limit(1)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    return None


async def _resolve_authenticated_user(
    db: AsyncSession, auth_response: Any, fallback_email: Optional[str] = None
) -> User:
    """Convert a WorkOS auth response into a validated local user."""

    if isinstance(auth_response, dict):
        workos_user = auth_response.get("user") or {}
        workos_user_id = workos_user.get("id")
        workos_email = workos_user.get("email") or fallback_email
    else:  # pragma: no cover - compatibility with older SDK response objects
        workos_user = getattr(auth_response, "user", None)
        workos_user_id = getattr(workos_user, "id", None) if workos_user else None
        workos_email = (
            getattr(workos_user, "email", fallback_email)
            if workos_user
            else fallback_email
        )

    if not workos_user_id:
        logger.error("WorkOS authentication response missing user id")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication provider error",
        )

    user = await _load_local_user(
        db,
        workos_user_id=workos_user_id,
        email=workos_email,
    )
    if user is None:
        logger.warning(
            "Authenticated WorkOS user lacks local account, workos_id=%s",
            workos_user_id,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    # Some deployments may not have an `is_active` column on the User model yet.
    # Treat a missing attribute as active by default to avoid crashing.
    if getattr(user, "is_active", True) is False:
        logger.warning("Authentication blocked for inactive user=%s", user.workos_id)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )

    return user


def build_access_token(user: User) -> str:
    """Generate a signed JWT for the supplied user context."""

    if not settings.jwt_secret_key:
        logger.error("JWT secret is not configured")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token signing is not configured",
        )

    issued_at = datetime.now(tz=timezone.utc)
    expires_delta = timedelta(seconds=settings.jwt_access_token_expires_seconds)
    payload = {
        "sub": user.workos_id,
        "email": user.email,
        "role": user.role,
        "iat": int(issued_at.timestamp()),
        "exp": int((issued_at + expires_delta).timestamp()),
    }
    token = jwt.encode(
        payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
    )
    logger.info("Issued access token for user %s", user.workos_id)
    return token


def token_ttl_seconds() -> int:
    """Return the configured lifetime for generated access tokens."""

    return settings.jwt_access_token_expires_seconds
