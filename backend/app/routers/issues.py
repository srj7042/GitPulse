from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.db_models import Issue, Repository, User
from app.models.schemas import IssueOut
from app.security import get_current_user_id

router = APIRouter(prefix="/api/issues", tags=["issues"])


@router.get("", response_model=List[IssueOut])
def list_issues(
    filter_by: str = Query(default="all", pattern="^(all|open|closed|assigned|created_by_me)$"),
    repo_id: Optional[str] = Query(default=None),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    username = user.github_username if user else ""

    q = (
        db.query(Issue, Repository)
        .join(Repository, Issue.repository_id == Repository.id)
        .filter(Issue.user_id == user_id, Repository.is_accessible.is_(True))
    )
    if repo_id:
        q = q.filter(Issue.repository_id == repo_id)

    if filter_by == "open":
        q = q.filter(Issue.state == "open")
    elif filter_by == "closed":
        q = q.filter(Issue.state == "closed")
    elif filter_by == "created_by_me":
        q = q.filter(Issue.author_username == username)

    rows = q.order_by(Issue.github_updated_at.desc()).limit(200).all()
    if filter_by == "assigned":
        rows = [(i, r) for i, r in rows if username and username in (i.assignees or [])]

    return [
        IssueOut(
            id=i.id,
            repository_id=r.id,
            repository_name=r.name,
            repository_full_name=r.full_name,
            number=i.number,
            title=i.title,
            body=i.body,
            state=i.state,
            author_username=i.author_username,
            author_avatar_url=i.author_avatar_url,
            assignees=i.assignees or [],
            labels=i.labels or [],
            comments_count=i.comments_count,
            html_url=i.html_url,
            github_created_at=i.github_created_at,
            github_updated_at=i.github_updated_at,
            closed_at=i.closed_at,
        )
        for i, r in rows
    ]
