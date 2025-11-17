"""Service layer for admin-driven user profile operations."""

from typing import List

from core.users.profile import service as user_profile_service
from models import User, UserRole
from sqlalchemy.ext.asyncio import AsyncSession
from utils.workos_sync import sync_role_to_workos
import logging

logger = logging.getLogger(__name__)


async def list_users(db: AsyncSession, skip: int = 0, limit: int = 50) -> List[User]:
    """Return paginated user records for administrative use."""

    return await user_profile_service.list_users(db, skip=skip, limit=limit)


async def get_user_by_workos_id(db: AsyncSession, workos_id: str) -> User:
    """Return a user by WorkOS identifier or raise when not found."""

    return await user_profile_service.ensure_user_by_workos_id(db, workos_id)


async def update_user_role(db: AsyncSession, workos_id: str, new_role: UserRole) -> tuple[User, bool]:
    """
    Update a user's role in both the database and WorkOS.
    
    This function:
    1. Updates the role in the local database
    2. Syncs the role to WorkOS (creates/updates membership as needed)
    
    Args:
        db: Database session
        workos_id: WorkOS user identifier
        new_role: New role to assign
    
    Returns:
        Tuple of (updated user object, workos_sync_success)
    """
    user = await user_profile_service.ensure_user_by_workos_id(db, workos_id)
    
    # Update role in database
    user.role = new_role
    await db.commit()
    await db.refresh(user)
    
    # Sync role to WorkOS (creates/updates membership as needed)
    workos_sync_success = await sync_role_to_workos(
        workos_user_id=workos_id,
        role=new_role
    )
    
    if workos_sync_success:
        logger.info(f"Successfully synced role to WorkOS for user {workos_id}")
    else:
        logger.warning(f"Failed to sync role to WorkOS for user {workos_id}")
    
    return user, workos_sync_success

