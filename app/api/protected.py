from fastapi import APIRouter, Depends

from app.core.security import require_scope

router = APIRouter(prefix="/protected", tags=["Protected Resources"])


@router.get("/profile")
def get_profile(
    agent=Depends(require_scope("agents:read")),
):
    return {
        "agent_id": agent["agent_id"],
        "message": "Authenticated access granted",
    }


@router.post("/execute")
def execute_action(
    agent=Depends(require_scope("agents:execute")),
):
    return {
        "agent_id": agent["agent_id"],
        "message": "Execution permission verified",
    }
