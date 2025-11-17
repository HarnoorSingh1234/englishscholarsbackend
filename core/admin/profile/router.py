"""Admin API routes for managing user profiles."""

import logging

from core.admin.profile import schemas, service
from core.users.profile import helpers
from database import get_db
from dependencies.auth import get_current_user
from dependencies.rbac import require_permission
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users/admin", tags=["admin-users"])


@router.get(
    "/",
    response_model=schemas.AdminUserListResponse,
    dependencies=[
        Depends(get_current_user),
        Depends(require_permission("users/admin", "read")),
    ],
)
async def list_admin_user_profiles(
    db: AsyncSession = Depends(get_db),
) -> schemas.AdminUserListResponse:
    """Return all user profiles for administrative review."""

    try:
        users = await service.list_users(db)
        data = [helpers.serialize_user_full(user) for user in users]
        return schemas.AdminUserListResponse(data=data)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to list user profiles for admin")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list user profiles",
        ) from exc


@router.get(
    "/{workos_id}",
    response_model=schemas.AdminUserDetailResponse,
    dependencies=[
        Depends(get_current_user),
        Depends(require_permission("users/admin", "read")),
    ],
)
async def get_admin_user_profile(
    workos_id: str,
    db: AsyncSession = Depends(get_db),
) -> schemas.AdminUserDetailResponse:
    """Return the detailed profile for a specific user."""

    try:
        user = await service.get_user_by_workos_id(db, workos_id)
        data = helpers.serialize_user_full(user)
        return schemas.AdminUserDetailResponse(data=data)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to retrieve user profile for admin: %s", workos_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user profile",
        ) from exc


@router.patch(
    "/{workos_id}/role",
    response_model=schemas.UpdateRoleResponse,
    dependencies=[
        Depends(get_current_user),
        Depends(require_permission("users/admin", "write")),
    ],
)
async def update_user_role(
    workos_id: str,
    request: schemas.UpdateRoleRequest,
    db: AsyncSession = Depends(get_db),
) -> schemas.UpdateRoleResponse:
    """
    Update a user's role in the database.
    
    """
    try:
        # Update role in database and WorkOS
        user, workos_synced = await service.update_user_role(db, workos_id, request.role)
        
        user_data = helpers.serialize_user_full(user)
        
        # Build response message
        if workos_synced:
            message = f"User role updated to {request.role.value} in both database and WorkOS"
        else:
            message = f"User role updated to {request.role.value} in database, but WorkOS sync failed"
        
        return schemas.UpdateRoleResponse(
            success=True,
            message=message,
            user=user_data,
            workos_synced=workos_synced,
        )
        
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to update user role: %s", workos_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user role",
        ) from exc

