from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.admin import require_admin
from app.core.database import get_db
from app.core.security import require_scope
from app.models.audit_log import AuditLog

router = APIRouter(prefix="/audit", tags=["Audit Logs"])


def build_audit_response(query, db, limit, offset):
    total_query = select(AuditLog.id).where(
        *query._where_criteria
    )
    total = len(db.scalars(total_query).all())

    logs = db.scalars(
        query.order_by(
            AuditLog.created_at.desc(),
            AuditLog.id.desc(),
        ).limit(limit).offset(offset)
    ).all()

    return {
        "items": [
            {
                "id": log.id,
                "event_type": log.event_type,
                "agent_id": log.agent_id,
                "success": log.success,
                "details": log.details,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/logs")
def list_own_audit_logs(
    agent_id: str | None = None,
    event_type: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_agent=Depends(require_scope("agents:read")),
):
    current_agent_id = current_agent["agent_id"]

    if agent_id and agent_id != current_agent_id:
        raise HTTPException(
            status_code=403,
            detail="You can only access your own audit logs",
        )

    query = select(AuditLog).where(
        AuditLog.agent_id == current_agent_id
    )

    if event_type:
        query = query.where(AuditLog.event_type == event_type)

    return build_audit_response(query, db, limit, offset)


@router.get(
    "/admin/logs",
    dependencies=[Depends(require_admin)],
)
def list_all_audit_logs(
    agent_id: str | None = None,
    event_type: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = select(AuditLog)

    if agent_id:
        query = query.where(AuditLog.agent_id == agent_id)

    if event_type:
        query = query.where(AuditLog.event_type == event_type)

    return build_audit_response(query, db, limit, offset)
