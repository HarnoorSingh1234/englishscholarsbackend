"""Role-based access control helpers for FastAPI dependencies."""

import logging
from typing import Optional

from fastapi import HTTPException, Request, status

logger = logging.getLogger(__name__)

# Generalized RBAC permissions for the commerce platform.
# Each role maps to a resource -> allowed actions matrix. The "*" resource grants
# the listed permissions on any route when more granular rules are not defined.
ROLE_RESOURCE_PERMISSIONS = {
    "admin": {
        "users": ["read", "write", "update", "delete"],
        "users/profile": ["read", "write", "update"],
        "users/admin": ["read", "write", "update", "delete"],
    },
    "user": {
        "users/profile": ["read", "write", "update"],
        "orders": ["read", "write"],
        "media": ["read"],
    },
}


def normalize_path(path: str) -> str:
    """Convert the incoming request path into a resource identifier."""

    if not path:
        return "root"

    stripped = path[1:] if path.startswith("/") else path
    segments = [segment for segment in stripped.split("/") if segment]
    if not segments:
        return "root"

    if segments[0] == "users":
        index = 1
        if len(segments) > index and segments[index].lower().startswith("v"):
            index += 1

        if len(segments) > index:
            next_segment = segments[index].lower()
            if next_segment == "me":
                return "users/profile"
            if next_segment == "admin":
                return "users/admin"
            if len(segments) > index + 1 and segments[index + 1].lower() in {
                "avatar",
                "profile",
            }:
                return "users"
            if next_segment == "profile":
                return "users/profile"
        return "users"

    # Prefer the first two segments to disambiguate nested resources (e.g. users/profile).
    if len(segments) >= 2:
        candidate = f"{segments[0]}/{segments[1]}"
        return candidate.lower()

    return segments[0].lower()


def translate_method_to_action(method: str) -> str:
    """Map an HTTP method to a CRUD-style permission keyword."""

    method_permission_mapping = {
        "GET": "read",
        "POST": "write",
        "PUT": "update",
        "PATCH": "update",
        "DELETE": "delete",
    }
    return method_permission_mapping.get(method.upper(), "read")


def has_permission(
    user_role: str, resource_name: str, required_permission: str
) -> bool:
    """Return True when the supplied role can perform the requested action."""

    role_permissions = ROLE_RESOURCE_PERMISSIONS.get(user_role)
    if not role_permissions:
        return False

    # Wildcard permissions permit all actions for unspecified resources.
    wildcard_actions = role_permissions.get("*")
    if wildcard_actions and required_permission in wildcard_actions:
        return True

    actions = role_permissions.get(resource_name)
    if actions and required_permission in actions:
        return True

    # Fallback to single-segment resource (e.g. "users" from "users/profile").
    if "/" in resource_name:
        parent_resource = resource_name.split("/", 1)[0]
        parent_actions = role_permissions.get(parent_resource)
        if parent_actions and required_permission in parent_actions:
            return True

    return False


def require_permission(
    resource: Optional[str] = None, permission: Optional[str] = None
):
    """Create a dependency that enforces RBAC for the given resource and permission."""

    def check_rbac(request: Request) -> bool:
        try:
            current_user = getattr(request.state, "current_user", None)
            if not current_user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required",
                )

            user_role = (
                current_user.get("role")
                if isinstance(current_user, dict)
                else getattr(current_user, "role", "agent")
            )
            resource_name = resource or normalize_path(str(request.url.path))
            required_permission = permission or translate_method_to_action(
                request.method
            )

            logger.info(
                "RBAC check: user=%s resource=%s permission=%s",
                user_role,
                resource_name,
                required_permission,
            )

            if not has_permission(user_role, resource_name, required_permission):
                logger.warning(
                    "Access denied: user=%s resource=%s permission=%s",
                    user_role,
                    resource_name,
                    required_permission,
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied. {user_role.title()} role lacks {required_permission} permission for {resource_name}",
                )

            logger.info(
                "Access granted: user=%s resource=%s permission=%s",
                user_role,
                resource_name,
                required_permission,
            )
            return True
        except HTTPException:
            raise
        except Exception as exc:
            logger.error("RBAC dependency error: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Authorization check failed",
            ) from exc

    return check_rbac


def require_admin(request: Request) -> dict:
    """Ensure the current user has admin-level permissions and return their context."""

    require_permission("users/admin", "read")(request)
    current_user = getattr(request.state, "current_user", {})
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    return current_user
