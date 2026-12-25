from fastapi import Header, HTTPException, status


def require_role(allowed_roles: set[str]):
    """Dependency enforcing role-based access control via X-Actor-Role header."""

    def _checker(
        x_actor_id: str = Header(default="anonymous"),
        x_actor_role: str = Header(default="viewer"),
    ) -> dict[str, str]:
        if x_actor_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{x_actor_role}' is not authorized. Required: {sorted(allowed_roles)}",
            )
        return {"actor_id": x_actor_id, "role": x_actor_role}

    return _checker
