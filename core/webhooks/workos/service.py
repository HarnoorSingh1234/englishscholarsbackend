"""Service layer for processing WorkOS webhook events."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from config import get_settings
from core.users.profile import service as user_service
from core.webhooks.workos import schemas
from fastapi import HTTPException, status
from models import UserRole
from sqlalchemy.ext.asyncio import AsyncSession
from utils.workos_sync import get_workos_client

logger = logging.getLogger(__name__)
settings = get_settings()

SUPPORTED_EVENTS = {
    "user.created",
    "user.updated",
    "user.deleted",
    "organization_membership.created",
    "organization_membership.updated",
    "organization_membership.deleted",
}


def verify_event(payload: bytes, signature: str) -> schemas.WorkOSWebhookEvent:
    """Validate a webhook payload signature and return the parsed event."""
    
    workos_client = get_workos_client()
    if workos_client is None:
        logger.error("WorkOS SDK is not available for webhook verification")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="WorkOS client unavailable",
        )

    if not settings.workos_webhook_secret:
        logger.error("WORKOS_WEBHOOK_SECRET is not configured")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Webhook secret is not configured",
        )

    try:
        # Use correct parameter names: event_body and event_signature
        event = workos_client.webhooks.verify_event(
            event_body=payload,
            event_signature=signature,
            secret=settings.workos_webhook_secret,
        )
        logger.info("Verified WorkOS webhook event %s", getattr(event, 'id', 'unknown'))
        
        # Convert to Pydantic schema
        event_dict = event.dict() if hasattr(event, 'dict') else event
        return schemas.WorkOSWebhookEvent.model_validate(event_dict)
        
    except ValueError as exc:
        logger.warning("Invalid WorkOS webhook signature: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid webhook signature",
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error verifying WorkOS webhook")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify webhook",
        ) from exc


async def handle_event(db: AsyncSession, event: schemas.WorkOSWebhookEvent) -> None:
    """Dispatch an incoming WorkOS webhook event to the appropriate handler."""
    
    event_type = event.event
    if event_type not in SUPPORTED_EVENTS:
        logger.info("Ignoring unsupported WorkOS event type %s", event_type)
        return

    # Handle user events
    if event_type.startswith("user."):
        user_payload = _extract_user_payload(event)
        if user_payload is None:
            logger.warning("WorkOS event %s missing user payload", event.id)
            return

        if event_type == "user.deleted":
            await _handle_user_deleted(db, user_payload.id)
        else:
            await _upsert_user(db, user_payload)
    
    # Handle organization membership events
    elif event_type.startswith("organization_membership."):
        membership_payload = _extract_membership_payload(event)
        if membership_payload is None:
            logger.warning("WorkOS event %s missing membership payload", event.id)
            return

        if event_type == "organization_membership.created":
            await _handle_membership_created(db, membership_payload)
        elif event_type == "organization_membership.updated":
            await _handle_membership_updated(db, membership_payload)
        elif event_type == "organization_membership.deleted":
            await _handle_membership_deleted(db, membership_payload)


def _extract_user_payload(
    event: schemas.WorkOSWebhookEvent,
) -> Optional[schemas.WorkOSUserData]:
    """Return the user payload from an event when available."""
    
    if isinstance(event.data, schemas.WorkOSUserData):
        return event.data
    if isinstance(event.data, dict):
        try:
            return schemas.WorkOSUserData.model_validate(event.data)
        except Exception as exc:
            logger.warning(
                "Unable to parse WorkOS user payload for event %s: %s", event.id, exc
            )
            return None
    return None


def _extract_membership_payload(
    event: schemas.WorkOSWebhookEvent,
) -> Optional[schemas.WorkOSMembershipData]:
    """Return the organization membership payload from an event when available."""
    
    if isinstance(event.data, schemas.WorkOSMembershipData):
        return event.data
    if isinstance(event.data, dict):
        try:
            return schemas.WorkOSMembershipData.model_validate(event.data)
        except Exception as exc:
            logger.warning(
                "Unable to parse WorkOS membership payload for event %s: %s", event.id, exc
            )
            return None
    return None


async def _upsert_user(db: AsyncSession, payload: schemas.WorkOSUserData) -> None:
    """Create or update a user based on WorkOS webhook payload - IDEMPOTENT."""
    
    if not payload.email:
        logger.warning(
            "Cannot process user %s without email in WorkOS payload", payload.id
        )
        return

    # Check if user exists by workos_id first
    existing = await user_service.get_user_by_workos_id(db, payload.id)
    
    # If not found by workos_id, check by email (handles race condition)
    if not existing:
        existing = await user_service.get_user_by_email(db, payload.email)
        
        # If found by email but missing workos_id, link them
        if existing and not existing.workos_id:
            logger.info(
                "Linking existing user %s to WorkOS ID %s",
                payload.email,
                payload.id
            )
            existing.workos_id = payload.id
            await db.commit()
            await db.refresh(existing)
    
    updates = _map_user_fields(payload)
    updates["email"] = payload.email

    if existing:
        logger.info("Updating existing user %s from WorkOS webhook", payload.id)
        
        # Update first_name and last_name directly
        if "first_name" in updates:
            existing.first_name = updates.pop("first_name")
        if "last_name" in updates:
            existing.last_name = updates.pop("last_name")
        
        # Remove fields that don't exist in User model
        updates.pop("display_name", None)
        
        await user_service.update_user(db, existing, updates)
        return

    # User doesn't exist - create new one
    logger.info("Creating new user %s from WorkOS webhook", payload.id)
    
    first_name = updates.pop("first_name", None)
    last_name = updates.pop("last_name", None)
    display_name = updates.pop("display_name", None)

    try:
        # Create user in DB with default user role
        await user_service.create_user(
            db,
            workos_id=payload.id,
            email=updates.pop("email"),
            role=UserRole.user,  # Default role
            first_name=first_name,
            last_name=last_name,
            data={"display_name": display_name} if display_name else {},
        )
        
        # Add user to default organization in WorkOS
        await _assign_to_default_organization(payload.id)
        
    except Exception as exc:
        # Handle race condition: user created between check and insert
        error_msg = str(exc).lower()
        if "duplicate key" in error_msg or "unique constraint" in error_msg:
            logger.info(
                "User %s already exists (race condition), linking WorkOS ID",
                payload.email
            )
            # Fetch the user and link their workos_id
            await db.rollback()
            existing = await user_service.get_user_by_email(db, payload.email)
            if existing and not existing.workos_id:
                existing.workos_id = payload.id
                await db.commit()
                await db.refresh(existing)
                logger.info("Linked user %s to WorkOS ID %s", payload.email, payload.id)
            return
        else:
            # Re-raise if it's a different error
            logger.error("Failed to create user %s: %s", payload.email, exc)
            raise


async def _assign_to_default_organization(workos_user_id: str) -> None:
    """Assign newly created user to default organization with user role."""
    
    workos_client = get_workos_client()
    if not workos_client:
        logger.error("WorkOS client unavailable for organization assignment")
        return
    
    if not settings.workos_organization_id:
        logger.warning("WORKOS_ORGANIZATION_ID not configured, skipping org assignment")
        return
    
    try:
        # Create organization membership with default "member" role
        membership = workos_client.user_management.create_organization_membership(
            user_id=workos_user_id,
            organization_id=settings.workos_organization_id,
            role_slug="org-user",  # Default role (maps to user)
        )
        
        membership_id = (
            membership.get('id') if isinstance(membership, dict) 
            else getattr(membership, 'id', 'unknown')
        )
        
        logger.info(
            "Added user %s to organization %s as 'member' (membership: %s)",
            workos_user_id,
            settings.workos_organization_id,
            membership_id
        )
        
    except Exception as exc:
        # Don't fail the whole webhook if org assignment fails
        logger.error(
            "Failed to assign user %s to default organization: %s",
            workos_user_id,
            exc,
            exc_info=True
        )


async def _handle_user_deleted(db: AsyncSession, workos_id: str) -> None:
    """Remove a user record when WorkOS reports deletion."""
    
    user = await user_service.get_user_by_workos_id(db, workos_id)
    if not user:
        logger.info("Received delete for unknown user %s", workos_id)
        return

    logger.info("Deleting user %s in response to WorkOS webhook", workos_id)
    await user_service.delete_user(db, user)


def _map_user_fields(payload: schemas.WorkOSUserData) -> Dict[str, Any]:
    """Translate WorkOS user payload fields into local model attributes."""
    
    updates: Dict[str, Any] = {}
    if payload.first_name is not None:
        updates["first_name"] = payload.first_name
    if payload.last_name is not None:
        updates["last_name"] = payload.last_name

    display_name = payload.display_name
    if not display_name and (payload.first_name or payload.last_name):
        display_name = " ".join(
            part for part in [payload.first_name, payload.last_name] if part
        )
    if display_name:
        updates["display_name"] = display_name

    if payload.state:
        inactive_states = {"inactive", "deactivated", "suspended"}
        updates["is_active"] = payload.state.lower() not in inactive_states

    return updates


def _map_workos_role_to_internal(workos_role: Optional[str]) -> UserRole:
    """Map WorkOS role slug to internal UserRole enum."""
    # Support both the org-specific slugs we use and legacy 'member' slug
    role_mapping = {
        "admin": UserRole.admin,
        "org-teacher": UserRole.teacher,
        "org-student": UserRole.student,
        "org-user": UserRole.user,
        "teacher": UserRole.teacher,  # fallback
        "student": UserRole.student,  # fallback
        "member": UserRole.user,      # legacy fallback
        None: UserRole.user,
    }
    return role_mapping.get(workos_role, UserRole.user)


async def _handle_membership_created(
    db: AsyncSession, 
    payload: schemas.WorkOSMembershipData
) -> None:
    """Handle new organization membership - sync role to DB."""
    
    logger.info(
        "User %s added to organization %s with role %s",
        payload.user_id,
        payload.organization_id,
        payload.role_slug or "member"
    )

    user = await user_service.get_user_by_workos_id(db, payload.user_id)
    if not user:
        logger.warning("User %s not found for membership creation", payload.user_id)
        return

    internal_role = _map_workos_role_to_internal(payload.role_slug)
    user.role = internal_role
    await db.commit()
    await db.refresh(user)
    
    logger.info(
        "Synced user %s role to %s from membership creation", 
        payload.user_id, 
        internal_role.value
    )


async def _handle_membership_updated(
    db: AsyncSession, 
    payload: schemas.WorkOSMembershipData
) -> None:
    """Handle membership role change - sync to DB."""
    
    logger.info(
        "User %s role updated in organization %s to %s",
        payload.user_id,
        payload.organization_id,
        payload.role_slug
    )

    user = await user_service.get_user_by_workos_id(db, payload.user_id)
    if not user:
        logger.warning("User %s not found for membership update", payload.user_id)
        return

    internal_role = _map_workos_role_to_internal(payload.role_slug)
    user.role = internal_role
    await db.commit()
    await db.refresh(user)
    
    logger.info(
        "Synced user %s role to %s from membership update", 
        payload.user_id, 
        internal_role.value
    )


async def _handle_membership_deleted(
    db: AsyncSession, 
    payload: schemas.WorkOSMembershipData
) -> None:
    """Handle membership removal - downgrade to default role."""
    
    logger.info(
        "User %s removed from organization %s",
        payload.user_id,
        payload.organization_id
    )

    user = await user_service.get_user_by_workos_id(db, payload.user_id)
    if not user:
        logger.warning("User %s not found for membership deletion", payload.user_id)
        return

    user.role = UserRole.user
    await db.commit()
    await db.refresh(user)
    
    logger.info(
        "User %s downgraded to user role after membership removal", 
        payload.user_id
    )
