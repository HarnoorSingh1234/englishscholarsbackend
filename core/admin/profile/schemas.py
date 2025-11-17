"""Schemas for admin user profile operations."""

from pydantic import BaseModel

from core.users.profile.schemas import SuccessResponse, UserProfileResponse
from models import UserRole

AdminUserDetailResponse = SuccessResponse[UserProfileResponse]
AdminUserListResponse = SuccessResponse[list[UserProfileResponse]]


class UpdateRoleRequest(BaseModel):
    """Request schema for updating user role"""
    role: UserRole


class PromoteRequest(BaseModel):
    """Request schema to promote a user by email to a role."""
    email: str
    role: UserRole


class PromoteResponse(BaseModel):
    """Minimal response for promote-by-email endpoint."""
    success: bool
    message: str
    workos_synced: bool


class UpdateRoleResponse(BaseModel):
    """Response schema for role update"""
    success: bool
    message: str
    user: UserProfileResponse
    workos_synced: bool

