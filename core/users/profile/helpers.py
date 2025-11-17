"""Helper utilities for user profile routes."""

from core.users.profile import schemas, service
from models import User


def _avatar_url(user: User) -> str | None:
    """Return the CDN URL for a user's avatar when available."""

    # Prefer avatar stored on the related profile (new `usertable`), fall back to user.avatar_key
    key = None
    if hasattr(user, "profile") and getattr(user, "profile"):
        key = getattr(user.profile, "avatar_key", None)
    if not key:
        key = getattr(user, "avatar_key", None)
    return service.generate_avatar_url(key) if key else None


def serialize_user_full(user: User) -> schemas.UserProfileResponse:
    """Convert a User ORM instance into a detailed response schema."""
    # Pull profile fields from the related UserProfile when available
    profile = getattr(user, "profile", None)
    return schemas.UserProfileResponse(
        id=user.id,
        workos_id=user.workos_id,
        email=user.email,
        role=user.role,
        first_name=getattr(profile, "first_name", None) or getattr(user, "first_name", None),
        last_name=getattr(profile, "last_name", None) or getattr(user, "last_name", None),
        display_name=getattr(profile, "display_name", None) or getattr(user, "display_name", None) or getattr(user, "username", None),
        phone_number=getattr(profile, "phone_number", None) or getattr(user, "phone_number", None),
        address_line1=getattr(profile, "address_line1", None) or getattr(user, "address_line1", None),
        address_line2=getattr(profile, "address_line2", None) or getattr(user, "address_line2", None),
        city=getattr(profile, "city", None) or getattr(user, "city", None),
        state=getattr(profile, "state", None) or getattr(user, "state", None),
        postal_code=getattr(profile, "postal_code", None) or getattr(user, "postal_code", None),
        country=getattr(profile, "country", None) or getattr(user, "country", None),
        notes=getattr(profile, "notes", None) or getattr(user, "notes", None),
        avatar_key=(getattr(profile, "avatar_key", None) or getattr(user, "avatar_key", None)),
        avatar_url=_avatar_url(user),
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def serialize_user_public(user: User) -> schemas.PublicUserProfileResponse:
    """Convert a User ORM instance into a limited-public response schema."""
    profile = getattr(user, "profile", None)
    return schemas.PublicUserProfileResponse(
        workos_id=user.workos_id,
        display_name=getattr(profile, "display_name", None) or getattr(user, "display_name", None) or getattr(user, "username", None),
        first_name=getattr(profile, "first_name", None) or getattr(user, "first_name", None),
        last_name=getattr(profile, "last_name", None) or getattr(user, "last_name", None),
        avatar_url=_avatar_url(user),
        role=user.role,
    )
