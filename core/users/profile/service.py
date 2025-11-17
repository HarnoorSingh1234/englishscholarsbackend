"""Service layer for user profile CRUD operations."""

import logging
import os
from typing import Any, Dict, List, Optional
from uuid import uuid4

from config import get_settings
from fastapi import HTTPException, status
from models import User, UserProfile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from utils import s3

logger = logging.getLogger(__name__)
settings = get_settings()

_PROFILE_MUTABLE_FIELDS = {
    "first_name",
    "last_name",
    "display_name",
    "phone_number",
    "address_line1",
    "address_line2",
    "city",
    "state",
    "postal_code",
    "country",
    "notes",
}


async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
    """Retrieve a user by their email address."""
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()

async def list_users(db: AsyncSession, skip: int = 0, limit: int = 50) -> List[User]:
    """Return users ordered by creation time."""

    stmt = select(User).order_by(User.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_user_by_workos_id(db: AsyncSession, workos_id: str) -> Optional[User]:
    """Return the user for the provided WorkOS identifier if present."""

    stmt = select(User).where(User.workos_id == workos_id)
    result = await db.execute(stmt)
    return result.scalars().first()


async def ensure_user_by_workos_id(db: AsyncSession, workos_id: str) -> User:
    """Return the user for the provided WorkOS identifier or raise 404."""

    user = await get_user_by_workos_id(db, workos_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user


async def create_user(
    db: AsyncSession,
    *,
    workos_id: str,
    email: str,
    role: str,
    data: Optional[dict] = None,
    first_name: Optional[str] = None,
    last_name: Optional[str] = None,
) -> User:
    """Persist a new user record sourced from WorkOS data."""

    user_data = data.copy() if data else {}
    user_data.pop("display_name", None)  # Remove - goes to UserProfile

    user = User(
        workos_id=workos_id,
        email=email,
        role=role,
        first_name=first_name,
        last_name=last_name,
        **user_data,
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        logger.warning("Failed to create user %s: %s", email, exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists",
        ) from exc

    await db.refresh(user)

    # Optionally create UserProfile for display_name
    if data and data.get("display_name"):
        profile = await _get_or_create_profile(db, user)
        profile.display_name = data["display_name"]
        await db.commit()
        await db.refresh(profile)

    return user


async def update_user(
    db: AsyncSession,
    user: User,
    updates: dict,
) -> User:
    """Apply partial updates to an existing user record."""

    for key, value in updates.items():
        setattr(user, key, value)

    await db.commit()
    await db.refresh(user)
    return user


async def delete_user(db: AsyncSession, user: User) -> None:
    """Remove a user record and associated avatar asset."""

    if user.avatar_key:
        try:
            s3.delete_object(user.avatar_key)
        except Exception as exc:  # pragma: no cover - deletion best effort
            logger.warning("Failed to delete avatar key=%s: %s", user.avatar_key, exc)

    await db.delete(user)
    await db.commit()


async def update_profile(
    db: AsyncSession,
    *,
    current_user: Dict[str, Any],
    updates: Dict[str, Any],
    target_workos_id: Optional[str] = None,
) -> User:
    """Update profile details for the current or specified user."""

    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    target_id = target_workos_id or current_user.get("workos_id")
    if not target_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User identifier is missing",
        )

    is_admin = current_user.get("role") == "admin"
    if target_id != current_user.get("workos_id") and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorised to update this profile",
        )

    user = await ensure_user_by_workos_id(db, target_id)
    sanitized_updates = _filter_profile_updates(
        updates,
        include_status=is_admin,
    )

    if not sanitized_updates:
        return user

    # Ensure a UserProfile exists and apply updates there
    profile = await _get_or_create_profile(db, user)

    # Apply allowed updates to profile fields
    for key, value in sanitized_updates.items():
        if hasattr(profile, key):
            setattr(profile, key, value)

    # Mirror avatar_key to main User row if present for backwards compatibility
    if getattr(profile, "avatar_key", None):
        user.avatar_key = profile.avatar_key

    await db.commit()
    await db.refresh(profile)
    await db.refresh(user)
    return user


async def delete_profile(
    db: AsyncSession,
    *,
    current_user: Dict[str, Any],
    target_workos_id: Optional[str] = None,
) -> None:
    """Delete the profile for the current user or a specified target."""

    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    target_id = target_workos_id or current_user.get("workos_id")
    if not target_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User identifier is missing",
        )

    is_admin = current_user.get("role") == "admin"
    if target_id != current_user.get("workos_id") and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorised to delete this profile",
        )

    user = await ensure_user_by_workos_id(db, target_id)

    # Delete only the profile record (leave User account intact)
    stmt = select(UserProfile).where(UserProfile.user_id == user.id)
    result = await db.execute(stmt)
    profile = result.scalars().first()
    if profile:
        # attempt to delete avatar from S3 if present
        if getattr(profile, "avatar_key", None):
            try:
                s3.delete_object(profile.avatar_key)
            except Exception as exc:  # pragma: no cover - best-effort
                logger.warning("Failed to delete avatar key=%s: %s", profile.avatar_key, exc)

        await db.delete(profile)
        await db.commit()


def build_avatar_key(workos_id: str, filename: str) -> str:
    """Return the S3 key used for storing user profile images."""
    safe_id = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in workos_id)
    # Generate a UUID-based filename to avoid collisions while preserving the extension
    _, ext = os.path.splitext(filename or "")
    unique_name = f"{uuid4().hex}{ext}" if ext else uuid4().hex
    return f"profiles/{safe_id}/{unique_name}"


def generate_avatar_upload(
    key: str, content_type: str
) -> Dict[str, str | Dict[str, str]]:
    """Return presigned data for uploading a new avatar image."""

    return s3.generate_presigned_upload(key, content_type)


def generate_avatar_url(key: str) -> Optional[str]:
    """Return a CDN-friendly URL for the stored avatar."""

    if not key:
        return None

    if getattr(settings, "cloudfront_domain", ""):
        return f"https://{settings.cloudfront_domain}/{key}"

    return s3.generate_presigned_get(key)


async def prepare_avatar_upload(
    db: AsyncSession,
    *,
    current_user: Dict[str, Any],
    filename: str,
    content_type: str,
    target_workos_id: Optional[str] = None,
    mode: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate and persist a new avatar key for the chosen user."""

    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    target_id = target_workos_id or current_user.get("workos_id")
    if not target_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User identifier is missing",
        )

    is_admin = current_user.get("role") == "admin"
    if target_id != current_user.get("workos_id") and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorised to modify this avatar",
        )

    user = await ensure_user_by_workos_id(db, target_id)
    key = build_avatar_key(user.workos_id, filename)
    # Support optional direct PUT url for programmatic uploads
    if mode and mode.lower() in {"put", "put-loose"}:
        if mode.lower() == "put-loose":
            # Do not bind Content-Type into the signature (looser) and do NOT sign ACL to avoid
            # requiring PutObjectAcl permission which can cause AccessDenied for presigned PUTs.
            put = s3.generate_presigned_put(
                key, None, include_content_type=False, include_acl=False
            )
        else:
            put = s3.generate_presigned_put(key, content_type)
        # Persist avatar_key on the profile (create if missing) and mirror to user
        profile = await _get_or_create_profile(db, user)
        profile.avatar_key = key
        user.avatar_key = key
        await db.commit()
        await db.refresh(profile)
        await db.refresh(user)
        return {
            "key": key,
            "upload": put,
            "cdn_url": generate_avatar_url(profile.avatar_key or key),
        }

    upload = generate_avatar_upload(key, content_type)
    profile = await _get_or_create_profile(db, user)
    profile.avatar_key = key
    user.avatar_key = key
    await db.commit()
    await db.refresh(profile)
    await db.refresh(user)
    return {
        "key": key,
        "upload": upload,
        "cdn_url": generate_avatar_url(profile.avatar_key or key),
    }


async def _get_or_create_profile(db: AsyncSession, user: User) -> UserProfile:
    """Return existing UserProfile for `user` or create one."""

    stmt = select(UserProfile).where(UserProfile.user_id == user.id)
    result = await db.execute(stmt)
    profile = result.scalars().first()
    if profile:
        return profile

    profile = UserProfile(user_id=user.id)
    db.add(profile)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        # Try to re-query in case of race
        result = await db.execute(stmt)
        profile = result.scalars().first()
        if profile:
            return profile
        raise

    await db.refresh(profile)
    return profile


def _filter_profile_updates(
    updates: Dict[str, Any], *, include_status: bool
) -> Dict[str, Any]:
    """Sanitize update payloads to prevent modifications to restricted fields."""

    allowed_fields = set(_PROFILE_MUTABLE_FIELDS)
    sanitized: Dict[str, Any] = {}

    for key, value in updates.items():
        if key == "is_active":
            if include_status and value is not None:
                sanitized[key] = value
            continue

        if key in allowed_fields:
            sanitized[key] = value

    return sanitized
