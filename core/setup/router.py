"""One-time admin setup route."""

import logging

from database import get_db
from fastapi import APIRouter, Depends, HTTPException, status
from models import User, UserRole
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.workos_sync import sync_role_to_workos

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/setup", tags=["Setup"])


@router.post("/make-admin")
async def make_admin(
    db: AsyncSession = Depends(get_db),
):
    """
    Simple route to promote harnoorsingharora2005@gmail.com to admin.
    
    Just call: POST /api/setup/make-admin
    """
    target_email = "harnoorsingharora2005@gmail.com"
    
    # Find user by email
    result = await db.execute(
        select(User).where(User.email == target_email)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with email {target_email} not found. Please sign up first.",
        )
    
    # Check if already admin
    if user.role == UserRole.admin:
        return {
            "success": True,
            "message": "User is already an admin",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "role": user.role.value,
            }
        }
    
    # Update role in database
    user.role = UserRole.admin
    await db.commit()
    await db.refresh(user)
    
    # Sync role to WorkOS (creates/updates membership as needed)
    workos_synced = await sync_role_to_workos(
        workos_user_id=user.workos_id,
        role=UserRole.admin
    )
    
    if workos_synced:
        logger.info(f"Successfully synced admin role to WorkOS for user {user.email}")
    else:
        logger.warning(f"Failed to sync admin role to WorkOS for user {user.email}")
    
    # Build response message
    message = "User promoted to admin successfully in both database and WorkOS" if workos_synced else "User promoted to admin in database, but WorkOS sync failed"
    
    return {
        "success": True,
        "message": message,
        "user": {
            "id": str(user.id),
            "email": user.email,
            "role": user.role.value,
        },
        "workos_synced": workos_synced,
    }
