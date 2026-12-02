from typing import Any, Dict

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.db_models import Commit, Issue, PullRequest, Repository, WorkflowRun
from app.security import get_current_user_id

router = APIRouter(prefix="/api/search", tags=["search"])


@router.get("")
def global_search(
    q: str = Query(..., min_length=1, max_length=200),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    term = f"%{q.strip()}%"

    repos = (
        db.query(Repository)
        .filter(
            Repository.user_id == user_id,
            Repository.is_accessible.is_(True),
            or_(Repository.name.ilike(term), Repository.full_name.ilike(term), Repository.description.ilike(term)),
        )
        .limit(8)
        .all()
    )

    commits = (
        db.query(Commit, Repository)
        .join(Repository, Commit.repository_id == Repository.id)
        .filter(
            Commit.user_id == user_id,
            Repository.is_accessible.is_(True),
            or_(
                Commit.message.ilike(term),
                Commit.sha.ilike(term),
                Commit.author_name.ilike(term),
                Commit.author_github_username.ilike(term),
            ),
        )
        .order_by(Commit.author_date.desc())
        .limit(10)
        .all()
    )

    prs = (
        db.query(PullRequest, Repository)
        .join(Repository, PullRequest.repository_id == Repository.id)
        .filter(
            PullRequest.user_id == user_id,
            Repository.is_accessible.is_(True),
            or_(PullRequest.title.ilike(term), PullRequest.author_username.ilike(term)),
        )
        .order_by(PullRequest.github_updated_at.desc())
        .limit(8)
        .all()
    )

    issues = (
        db.query(Issue, Repository)
        .join(Repository, Issue.repository_id == Repository.id)
        .filter(
            Issue.user_id == user_id,
            Repository.is_accessible.is_(True),
            or_(Issue.title.ilike(term), Issue.author_username.ilike(term)),
        )
        .order_by(Issue.github_updated_at.desc())
        .limit(8)
        .all()
    )

    runs = (
        db.query(WorkflowRun, Repository)
        .join(Repository, WorkflowRun.repository_id == Repository.id)
        .filter(
            WorkflowRun.user_id == user_id,
            Repository.is_accessible.is_(True),
            WorkflowRun.workflow_name.ilike(term),
        )
        .order_by(WorkflowRun.github_created_at.desc())
        .limit(8)
        .all()
    )

    return {
        "repositories": [
            {"id": r.id, "name": r.name, "full_name": r.full_name, "language": r.language}
            for r in repos
        ],
        "commits": [
            {
                "id": c.id,
                "sha": c.sha,
                "message": c.message.splitlines()[0] if c.message else "",
                "author": c.author_github_username or c.author_name,
                "repository_name": r.full_name,
                "author_date": c.author_date,
            }
            for c, r in commits
        ],
        "pull_requests": [
            {
                "id": p.id,
                "number": p.number,
                "title": p.title,
                "state": "merged" if p.is_merged else p.state,
                "repository_name": r.full_name,
                "html_url": p.html_url,
            }
            for p, r in prs
        ],
        "issues": [
            {
                "id": i.id,
                "number": i.number,
                "title": i.title,
                "state": i.state,
                "repository_name": r.full_name,
                "html_url": i.html_url,
            }
            for i, r in issues
        ],
        "workflow_runs": [
            {
                "id": w.id,
                "workflow_name": w.workflow_name,
                "run_number": w.run_number,
                "conclusion": w.conclusion or w.status,
                "repository_name": r.full_name,
                "html_url": w.html_url,
            }
            for w, r in runs
        ],
    }
