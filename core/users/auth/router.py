"""HTTP routes for authentication operations."""

from __future__ import annotations

import logging

from core.users.auth import schemas, service
from database import get_db
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/signup",
    response_model=schemas.LoginSuccessResponse,
    status_code=status.HTTP_201_CREATED,
)
async def signup(
    payload: schemas.SignupRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> schemas.LoginSuccessResponse:
    """Create a new user account with WorkOS and return a JWT."""

    try:
        user = await service.create_user_with_password(
            db,
            email=payload.email,
            password=payload.password,
            username=payload.username,
        )
        token = service.build_access_token(user)
        response = schemas.LoginResponse(
            access_token=token,
            expires_in=service.token_ttl_seconds(),
        )
        return schemas.LoginSuccessResponse(data=response)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected error during signup for email=%s", payload.email)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create user account",
        ) from exc


@router.post(
    "/login",
    response_model=schemas.LoginSuccessResponse,
    status_code=status.HTTP_200_OK,
)
async def login(
    payload: schemas.LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> schemas.LoginSuccessResponse:
    """Authenticate the user through WorkOS and return a local JWT."""

    try:
        user = await service.authenticate_user_with_password(
            db,
            email=payload.email,
            password=payload.password,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        token = service.build_access_token(user)
        response = schemas.LoginResponse(
            access_token=token,
            expires_in=service.token_ttl_seconds(),
        )
        return schemas.LoginSuccessResponse(data=response)
    except HTTPException:
        raise
    except Exception as exc:  # pragma: no cover - defensive logging
        logger.exception("Unexpected error during login for email=%s", payload.email)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to issue access token",
        ) from exc



