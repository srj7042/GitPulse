from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.db_models import PullRequest, Repository, User
from app.models.schemas import PullRequestOut
from app.security import get_current_user_id

router = APIRouter(prefix="/api/pull-requests", tags=["pull_requests"])


@router.get("", response_model=List[PullRequestOut])
def list_pull_requests(
    filter_by: str = Query(
        default="all",
        pattern="^(all|open|closed|merged|draft|awaiting_review|created_by_me)$",
    ),
    repo_id: Optional[str] = Query(default=None),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    username = user.github_username if user else ""

    q = (
        db.query(PullRequest, Repository)
        .join(Repository, PullRequest.repository_id == Repository.id)
        .filter(PullRequest.user_id == user_id, Repository.is_accessible.is_(True))
    )
    if repo_id:
        q = q.filter(PullRequest.repository_id == repo_id)

    if filter_by == "open":
        q = q.filter(PullRequest.state == "open")
    elif filter_by == "closed":
        q = q.filter(PullRequest.state == "closed", PullRequest.is_merged.is_(False))
    elif filter_by == "merged":
        q = q.filter(PullRequest.is_merged.is_(True))
    elif filter_by == "draft":
        q = q.filter(PullRequest.is_draft.is_(True))
    elif filter_by == "awaiting_review":
        q = q.filter(PullRequest.state == "open", PullRequest.review_status == "pending")
    elif filter_by == "created_by_me":
        q = q.filter(PullRequest.author_username == username)

    rows = q.order_by(PullRequest.github_updated_at.desc()).limit(200).all()
    return [
        PullRequestOut(
            id=pr.id,
            repository_id=repo.id,
            repository_name=repo.name,
            repository_full_name=repo.full_name,
            number=pr.number,
            title=pr.title,
            body=pr.body,
            state=pr.state,
            is_draft=pr.is_draft,
            is_merged=pr.is_merged,
            review_status=pr.review_status,
            author_username=pr.author_username,
            author_avatar_url=pr.author_avatar_url,
            requested_reviewers=pr.requested_reviewers or [],
            source_branch=pr.source_branch,
            target_branch=pr.target_branch,
            additions=pr.additions,
            deletions=pr.deletions,
            changed_files=pr.changed_files,
            mergeable=pr.mergeable,
            mergeable_state=pr.mergeable_state,
            html_url=pr.html_url,
            github_created_at=pr.github_created_at,
            github_updated_at=pr.github_updated_at,
            merged_at=pr.merged_at,
            closed_at=pr.closed_at,
        )
        for pr, repo in rows
    ]
