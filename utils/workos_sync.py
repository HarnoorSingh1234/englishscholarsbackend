"""Utility functions for syncing data to WorkOS."""

import logging
from typing import Optional
from workos import WorkOSClient

from config import get_settings
from models import UserRole

logger = logging.getLogger(__name__)

# Initialize WorkOS client globally
settings = get_settings()
try:
    if settings.workos_api_key:
        _workos_client = WorkOSClient(
            api_key=settings.workos_api_key,
            client_id=settings.workos_client_id if hasattr(settings, 'workos_client_id') else None
        )
        logger.info("WorkOS client initialized successfully")
    else:
        logger.warning("WorkOS API key is not configured")
        _workos_client = None
except Exception as e:
    logger.error(f"WorkOS client initialization failed: {e}")
    _workos_client = None


# Map our UserRole enum to WorkOS role slugs
# Use org-specific slugs so WorkOS emits the correct membership role values
ROLE_SLUG_MAPPING = {
    UserRole.user: "org-user",
    UserRole.student: "org-student",
    UserRole.teacher: "org-teacher",
    UserRole.admin: "admin",
}


def get_workos_client() -> Optional[WorkOSClient]:
    """Get the global WorkOS client instance."""
    return _workos_client


def get_role_slug(user_role: UserRole) -> str:
    """Convert UserRole enum to WorkOS role slug."""
    return ROLE_SLUG_MAPPING.get(user_role, "member")


async def sync_role_to_workos(workos_user_id: str, role: UserRole) -> bool:
    """
    Sync a user's role to WorkOS by managing their organization membership.
    
    This function:
    1. Checks if user has membership in the default organization
    2. Creates membership if needed, or updates existing one
    3. Sets the role on the membership
    
    Args:
        workos_user_id: The WorkOS user ID
        role: The UserRole enum value to assign
    
    Returns:
        True if successful, False otherwise
    """
    if not _workos_client:
        logger.error("WorkOS client is not initialized, cannot sync role")
        return False
    
    if not settings.workos_organization_id:
        logger.error("WORKOS_ORGANIZATION_ID is not configured, cannot sync role")
        return False
    
    role_slug = get_role_slug(role)
    
    try:
        # List user's organization memberships
        memberships_response = _workos_client.user_management.list_organization_memberships(
            user_id=workos_user_id
        )
        
        # Handle response - it's a ListResponse object with .data attribute
        memberships_data = []
        if hasattr(memberships_response, 'data'):
            memberships_data = memberships_response.data
        elif isinstance(memberships_response, dict):
            memberships_data = memberships_response.get('data', [])
        
        # Check if user already has a membership in our organization
        existing_membership_id = None
        for membership in memberships_data:
            # Handle both dict and object formats
            org_id = membership.get('organization_id') if isinstance(membership, dict) else getattr(membership, 'organization_id', None)
            if org_id == settings.workos_organization_id:
                existing_membership_id = membership.get('id') if isinstance(membership, dict) else getattr(membership, 'id', None)
                logger.info(f"Found existing membership {existing_membership_id} for user {workos_user_id}")
                break
        
        if existing_membership_id:
            # Update existing membership role
            _workos_client.user_management.update_organization_membership(
                organization_membership_id=existing_membership_id,
                role_slug=role_slug
            )
            logger.info(f"Updated role to '{role.value}' (slug: '{role_slug}') for user {workos_user_id}")
        else:
            # Create new organization membership
            membership = _workos_client.user_management.create_organization_membership(
                user_id=workos_user_id,
                organization_id=settings.workos_organization_id,
                role_slug=role_slug
            )
            membership_id = membership.get('id') if isinstance(membership, dict) else getattr(membership, 'id', None)
            logger.info(f"Created membership {membership_id} with role '{role.value}' (slug: '{role_slug}') for user {workos_user_id}")
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to sync role to WorkOS for user {workos_user_id}: {e}", exc_info=True)
        return False
