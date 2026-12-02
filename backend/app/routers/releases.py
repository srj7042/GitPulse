from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.db_models import Release, Repository
from app.models.schemas import ReleaseOut
from app.security import get_current_user_id

router = APIRouter(prefix="/api/releases", tags=["releases"])


@router.get("", response_model=List[ReleaseOut])
def list_releases(
    repo_id: Optional[str] = Query(default=None),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Release, Repository)
        .join(Repository, Release.repository_id == Repository.id)
        .filter(Release.user_id == user_id, Repository.is_accessible.is_(True))
    )
    if repo_id:
        q = q.filter(Release.repository_id == repo_id)

    rows = q.order_by(Release.published_at.desc().nullslast(), Release.github_created_at.desc()).limit(100).all()
    return [
        ReleaseOut(
            id=rel.id,
            repository_id=repo.id,
            repository_name=repo.name,
            repository_full_name=repo.full_name,
            tag_name=rel.tag_name,
            name=rel.name,
            body=rel.body,
            is_prerelease=rel.is_prerelease,
            is_draft=rel.is_draft,
            author_username=rel.author_username,
            html_url=rel.html_url,
            published_at=rel.published_at,
            github_created_at=rel.github_created_at,
        )
        for rel, repo in rows
    ]
