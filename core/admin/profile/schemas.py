"""Schemas for admin user profile operations."""

from pydantic import BaseModel

from core.users.profile.schemas import SuccessResponse, UserProfileResponse
from models import UserRole

AdminUserDetailResponse = SuccessResponse[UserProfileResponse]
AdminUserListResponse = SuccessResponse[list[UserProfileResponse]]


class UpdateRoleRequest(BaseModel):
    """Request schema for updating user role"""
    role: UserRole


class UpdateRoleResponse(BaseModel):
    """Response schema for role update"""
    success: bool
    message: str
    user: UserProfileResponse
    workos_synced: bool

