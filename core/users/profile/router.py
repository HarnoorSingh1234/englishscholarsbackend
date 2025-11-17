"""API routes for managing user profiles."""

import logging

from core.users.profile import helpers, schemas, service
from database import get_db
from dependencies.auth import get_current_user
from dependencies.rbac import require_permission
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["users"])


# TODO: test all these routes (some are not working)
@router.get(
    "/me",
    response_model=schemas.SuccessResponse[schemas.UserProfileResponse],
)
async def get_my_profile(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> schemas.SuccessResponse[schemas.UserProfileResponse]:
    """Return the authenticated user's complete profile details."""

    try:
        workos_id = current_user["workos_id"]
        user = await service.ensure_user_by_workos_id(db, workos_id)
        return schemas.SuccessResponse(data=helpers.serialize_user_full(user))
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception(
            "Failed to load profile for user %s", current_user.get("workos_id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to load profile",
        ) from exc


@router.get(
    "/{workos_id}",
    response_model=schemas.SuccessResponse[schemas.PublicUserProfileResponse],
    dependencies=[
        Depends(get_current_user),
        Depends(require_permission("users/profile", "read")),
    ],
)
async def get_user_profile(
    workos_id: str,
    db: AsyncSession = Depends(get_db),
) -> schemas.SuccessResponse[schemas.PublicUserProfileResponse]:
    """Return a limited public profile for the requested user."""

    try:
        user = await service.ensure_user_by_workos_id(db, workos_id)
        return schemas.SuccessResponse(data=helpers.serialize_user_public(user))
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to retrieve profile for WorkOS ID %s", workos_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user profile",
        ) from exc

@router.put(
    "/me",
    response_model=schemas.SuccessResponse[schemas.UserProfileResponse],
    dependencies=[
        Depends(get_current_user),
        Depends(require_permission("users/profile", "update")),
    ],
)
async def update_my_profile(
    payload: schemas.UserProfileUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> schemas.SuccessResponse[schemas.UserProfileResponse]:
    """Update the authenticated user's profile."""

    try:
        updates = payload.model_dump(exclude_unset=True)
        user = await service.update_profile(
            db,
            current_user=current_user,
            updates=updates,
        )
        return schemas.SuccessResponse(data=helpers.serialize_user_full(user))
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception(
            "Failed to update profile for WorkOS ID %s", current_user.get("workos_id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user profile",
        ) from exc


@router.delete(
    "/me",
    response_model=schemas.SuccessResponse[schemas.UserProfileResponse],
    dependencies=[
        Depends(get_current_user),
        Depends(require_permission("users/profile", "update")),
    ],
)
async def delete_my_profile(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> schemas.SuccessResponse[schemas.UserProfileResponse]:
    """Delete the authenticated user's profile record."""

    try:
        await service.delete_profile(
            db,
            current_user=current_user,
        )
        return schemas.SuccessResponse(data=None)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception(
            "Failed to delete profile for WorkOS ID %s", current_user.get("workos_id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete user profile",
        ) from exc


@router.put(
    "/me/avatar",
    response_model=schemas.SuccessResponse[schemas.AvatarUploadResponse],
    dependencies=[
        Depends(get_current_user),
        Depends(require_permission("users/profile", "update")),
    ],
)
async def update_my_avatar(
    payload: schemas.AvatarUploadRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    mode: str | None = None,
) -> schemas.SuccessResponse[schemas.AvatarUploadResponse]:
    """Generate upload details and persist a new avatar for the current user."""

    try:
        details = await service.prepare_avatar_upload(
            db,
            current_user=current_user,
            filename=payload.filename,
            content_type=payload.content_type,
            mode=mode,
        )
        # If mode=put, service returns {'key', 'upload': {'url','headers'}, 'cdn_url'}
        # Otherwise upload is the presigned POST form
        if isinstance(details.get("upload"), dict) and "url" in details["upload"]:
            response = schemas.AvatarUploadResponse(
                key=details["key"],
                upload=details["upload"],
                cdn_url=details.get("cdn_url"),
            )
        else:
            response = schemas.AvatarUploadResponse(**details)
        return schemas.SuccessResponse(data=response)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception(
            "Failed to update avatar for WorkOS ID %s", current_user.get("workos_id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate avatar upload",
        ) from exc
