"""Pydantic schemas for authentication endpoints."""

from __future__ import annotations

import re
from typing import Optional

from core.users.profile.schemas import SuccessResponse
from pydantic import BaseModel, EmailStr, Field, field_validator


class SignupRequest(BaseModel):
    """Request payload for user registration."""

    email: EmailStr = Field(..., description="Email address for the new user")
    password: str = Field(
        ..., min_length=8, description="User password for authentication"
    )
    username: Optional[str] = Field(None, description="Username for the user")

    @field_validator("password")
    def validate_password(cls, v: str) -> str:
        """Validate password meets security requirements."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"[0-9]", v):
            raise ValueError("Password must contain at least one number")
        return v


class LoginRequest(BaseModel):
    """Incoming request payload for generating an access token."""

    email: EmailStr = Field(..., description="Email address associated with the user")
    password: str = Field(
        ..., min_length=8, description="User password for authentication"
    )

    @field_validator("password")
    def validate_password(cls, v: str) -> str:
        """Validate password meets security requirements."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not re.search(r"[0-9]", v):
            raise ValueError("Password must contain at least one number")
        return v


class LoginResponse(BaseModel):
    """Response body containing the generated access token details."""

    access_token: str
    token_type: str = "Bearer"
    expires_in: Optional[int] = None


LoginSuccessResponse = SuccessResponse[LoginResponse]
