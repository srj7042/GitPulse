from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.db_models import ActivityEvent, Repository
from app.models.schemas import ActivityEventOut
from app.security import get_current_user_id

router = APIRouter(prefix="/api/activity", tags=["activity"])


@router.get("", response_model=List[ActivityEventOut])
def list_activity(
    repo_id: Optional[str] = Query(default=None),
    event_type: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    q = (
        db.query(ActivityEvent, Repository)
        .outerjoin(Repository, ActivityEvent.repository_id == Repository.id)
        .filter(ActivityEvent.user_id == user_id)
    )
    if repo_id:
        q = q.filter(ActivityEvent.repository_id == repo_id)
    if event_type and event_type != "all":
        q = q.filter(ActivityEvent.event_type == event_type)

    rows = q.order_by(ActivityEvent.occurred_at.desc()).limit(limit).all()
    return [
        ActivityEventOut(
            id=ev.id,
            repository_id=ev.repository_id,
            repository_name=repo.full_name if repo else None,
            event_type=ev.event_type,
            action=ev.action,
            actor_username=ev.actor_username,
            actor_avatar_url=ev.actor_avatar_url,
            title=ev.title,
            summary=ev.summary,
            html_url=ev.html_url,
            is_verified_webhook=ev.is_verified_webhook,
            occurred_at=ev.occurred_at,
        )
        for ev, repo in rows
    ]
