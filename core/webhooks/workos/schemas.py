"""Pydantic schemas for WorkOS webhook payloads."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from core.users.profile.schemas import SuccessResponse
from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


class WorkOSUserData(BaseModel):
    """Subset of WorkOS user fields included in webhook events."""

    model_config = ConfigDict(extra="allow")

    id: str
    object: str = "user"
    email: Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    display_name: Optional[str] = None
    email_verified: Optional[bool] = None
    profile_picture_url: Optional[HttpUrl] = None
    state: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class WorkOSMembershipData(BaseModel):
    """WorkOS organization membership data from webhook."""

    model_config = ConfigDict(extra="allow")

    id: str
    object: str = "organization_membership"
    user_id: str
    organization_id: str
    role: Optional[Dict[str, Any]] = None  # Role object with slug field
    status: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @property
    def role_slug(self) -> Optional[str]:
        """Extract role slug from role object."""
        if self.role and isinstance(self.role, dict):
            return self.role.get("slug")
        return None


class WorkOSWebhookEvent(BaseModel):
    """Envelope describing a WorkOS webhook notification."""

    model_config = ConfigDict(extra="allow")

    id: str
    event: str
    data: Optional[WorkOSUserData | WorkOSMembershipData | Dict[str, Any]] = None
    created_at: Optional[datetime] = None
    context: Dict[str, Any] = Field(default_factory=dict)


class WorkOSWebhookAck(BaseModel):
    """Body returned to acknowledge a WorkOS webhook."""

    message: str = "received"


WebhookResponse = SuccessResponse[WorkOSWebhookAck]
