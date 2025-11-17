"""Authentication dependencies and helpers."""

import logging
from functools import lru_cache
from typing import Any, Dict, Optional

import jwt
from config import get_settings
from database import get_db
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError, PyJWKClient
from models import User
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)
security = HTTPBearer(auto_error=False)

settings = get_settings()

try:
    from workos import WorkOSClient

    _workos_client: Optional[WorkOSClient] = WorkOSClient(
        api_key=settings.workos_api_key,
        client_id=settings.workos_client_id
    )
except (ImportError, ValueError) as exc:
    logger.warning("WorkOS client initialization failed: %s", exc)
    _workos_client = None


@lru_cache(maxsize=1)
def _get_jwk_client() -> Optional[PyJWKClient]:
    """Return a cached JWKS client for WorkOS token validation."""

    if _workos_client is None:
        return None
    try:
        jwks_url = _workos_client.user_management.get_jwks_url()
        return PyJWKClient(jwks_url)
    except Exception as exc:
        logger.error("Unable to initialize WorkOS JWKS client: %s", exc)
        return None


def _decode_token(token: str) -> Dict[str, Any]:
    """Decode a JWT issued via WorkOS using the configured algorithm."""

    algorithm = settings.jwt_algorithm.upper()
    try:
        if algorithm.startswith("HS"):
            if not settings.jwt_secret_key:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="JWT secret key is not configured",
                )
            payload = jwt.decode(
                token,
                settings.jwt_secret_key,
                algorithms=[algorithm],
                audience=settings.workos_client_id,
                options={"verify_aud": False},
            )
        else:
            jwk_client = _get_jwk_client()
            if jwk_client is None:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="WorkOS JWKS client is not available",
                )
            signing_key = jwk_client.get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=[algorithm],
                audience=settings.workos_client_id,
                options={"verify_aud": False},
            )
        logger.info("JWT successfully decoded for WorkOS user")
        return payload
    except InvalidTokenError as exc:
        logger.warning("Invalid JWT received: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
        ) from exc


def _get_workos_user(workos_user_id: str) -> Dict[str, Any]:
    """Fetch the WorkOS user profile for the supplied WorkOS user identifier."""

    if _workos_client is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="WorkOS client is not configured",
        )
    try:
        user = _workos_client.user_management.get_user(user_id=workos_user_id)
        logger.info("WorkOS user %s retrieved", workos_user_id)

        if isinstance(user, dict):
            user_id = user.get("id")
            email = user.get("email")
        else:  # pragma: no cover - backwards compatibility for older SDKs
            user_id = getattr(user, "id", None)
            email = getattr(user, "email", None)

        if not user_id:
            raise ValueError("WorkOS user response missing id")

        return {"id": user_id, "email": email}
    except Exception as exc:
        logger.error("Failed to retrieve WorkOS user %s: %s", workos_user_id, exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unable to validate user with WorkOS",
        ) from exc


async def _get_user_from_database(
    db: AsyncSession, workos_user_id: str
) -> Optional[User]:
    """Return the local user matching the WorkOS identifier if one exists."""

    stmt = select(User).where(User.workos_id == workos_user_id).limit(1)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if user:
        logger.info("User %s loaded from database", workos_user_id)
        return user
    logger.warning("No database user found for WorkOS ID %s", workos_user_id)
    return None


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Authenticate the request and return the current user context."""

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
        )

    token = credentials.credentials
    logger.info("Starting authentication flow for request %s", request.url.path)
    payload = _decode_token(token)
    workos_user_id = (
        payload.get("sub") or payload.get("workos_user_id") or payload.get("id")
    )
    if not workos_user_id:
        logger.error("JWT payload missing WorkOS user identifier")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
        )

    workos_user = _get_workos_user(workos_user_id)
    db_user = await _get_user_from_database(db, workos_user_id)
    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    current_user = {
        "id": str(db_user.id),
        "workos_id": db_user.workos_id,
        "email": workos_user["email"] or db_user.email,
        "role": db_user.role,
    }
    request.state.current_user = current_user
    logger.info(
        "Authentication successful for user %s with role %s",
        current_user["workos_id"],
        current_user["role"],
    )
    return current_user


async def get_current_user_required(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Require authentication and return the current user context.
    Alias for get_current_user to make the intent explicit.
    """
    return await get_current_user(request, credentials, db)


async def get_current_user_optional(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> Optional[Dict[str, Any]]:
    """
    Optionally authenticate and return the current user context if token is present.
    Returns None if no authentication credentials are provided.
    """
    if credentials is None:
        return None
    
    try:
        return await get_current_user(request, credentials, db)
    except HTTPException:
        return None
