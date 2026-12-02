from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.db_models import (
    Branch,
    Commit,
    Issue,
    PullRequest,
    Release,
    Repository,
    WorkflowRun,
)
from app.models.schemas import CommitSummaryOut, RepositoryOut
from app.security import get_current_user_id

router = APIRouter(prefix="/api/repositories", tags=["repositories"])


@router.get("", response_model=List[RepositoryOut])
def list_repositories(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    repos = (
        db.query(Repository)
        .filter(Repository.user_id == user_id, Repository.is_accessible.is_(True))
        .order_by(Repository.pushed_at.desc().nullslast(), Repository.name.asc())
        .all()
    )
    out: List[RepositoryOut] = []
    for repo in repos:
        open_prs_count = (
            db.query(PullRequest)
            .filter(PullRequest.repository_id == repo.id, PullRequest.state == "open")
            .count()
        )
        latest_c = (
            db.query(Commit)
            .filter(Commit.repository_id == repo.id)
            .order_by(Commit.author_date.desc())
            .first()
        )
        latest_out = (
            CommitSummaryOut(
                id=latest_c.id,
                sha=latest_c.sha,
                message=latest_c.message,
                repository_id=repo.id,
                repository_name=repo.name,
                repository_full_name=repo.full_name,
                branch=latest_c.branch,
                author_name=latest_c.author_name,
                author_email=latest_c.author_email,
                author_github_username=latest_c.author_github_username,
                author_avatar_url=latest_c.author_avatar_url,
                committer_name=latest_c.committer_name,
                committer_email=latest_c.committer_email,
                committer_github_username=latest_c.committer_github_username,
                author_date=latest_c.author_date,
                committer_date=latest_c.committer_date,
                pushed_at=latest_c.pushed_at,
                files_changed=latest_c.files_changed,
                additions=latest_c.additions,
                deletions=latest_c.deletions,
                verification_verified=latest_c.verification_verified,
                verification_reason=latest_c.verification_reason,
                associated_pr_number=latest_c.associated_pr_number,
                html_url=latest_c.html_url,
            )
            if latest_c
            else None
        )
        out.append(
            RepositoryOut(
                id=repo.id,
                github_repo_id=repo.github_repo_id,
                name=repo.name,
                full_name=repo.full_name,
                owner_login=repo.owner_login,
                description=repo.description,
                is_private=repo.is_private,
                visibility=repo.visibility,
                language=repo.language,
                languages_breakdown=repo.languages_breakdown or {},
                stargazers_count=repo.stargazers_count,
                forks_count=repo.forks_count,
                open_issues_count=repo.open_issues_count,
                open_prs_count=open_prs_count,
                default_branch=repo.default_branch,
                html_url=repo.html_url,
                pushed_at=repo.pushed_at,
                github_updated_at=repo.github_updated_at,
                latest_commit=latest_out,
            )
        )
    return out


@router.get("/{repo_id}")
def get_repository_detail(
    repo_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    repo = (
        db.query(Repository)
        .filter(Repository.id == repo_id, Repository.user_id == user_id, Repository.is_accessible.is_(True))
        .first()
    )
    if not repo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")

    branches = db.query(Branch).filter(Branch.repository_id == repo.id).order_by(Branch.name.asc()).all()
    commits = (
        db.query(Commit)
        .filter(Commit.repository_id == repo.id)
        .order_by(Commit.author_date.desc())
        .limit(30)
        .all()
    )
    prs = (
        db.query(PullRequest)
        .filter(PullRequest.repository_id == repo.id)
        .order_by(PullRequest.github_updated_at.desc())
        .limit(30)
        .all()
    )
    issues = (
        db.query(Issue)
        .filter(Issue.repository_id == repo.id)
        .order_by(Issue.github_updated_at.desc())
        .limit(30)
        .all()
    )
    runs = (
        db.query(WorkflowRun)
        .filter(WorkflowRun.repository_id == repo.id)
        .order_by(WorkflowRun.github_created_at.desc())
        .limit(20)
        .all()
    )
    releases = (
        db.query(Release)
        .filter(Release.repository_id == repo.id)
        .order_by(Release.published_at.desc().nullslast())
        .limit(20)
        .all()
    )

    return {
        "repository": {
            "id": repo.id,
            "name": repo.name,
            "full_name": repo.full_name,
            "description": repo.description,
            "visibility": repo.visibility,
            "is_private": repo.is_private,
            "language": repo.language,
            "languages_breakdown": repo.languages_breakdown or {},
            "stargazers_count": repo.stargazers_count,
            "forks_count": repo.forks_count,
            "open_issues_count": repo.open_issues_count,
            "default_branch": repo.default_branch,
            "html_url": repo.html_url,
            "pushed_at": repo.pushed_at,
        },
        "branches": [{"id": b.id, "name": b.name, "head_sha": b.head_sha, "is_protected": b.is_protected} for b in branches],
        "commits": [
            {
                "id": c.id,
                "sha": c.sha,
                "message": c.message,
                "author_name": c.author_name,
                "author_github_username": c.author_github_username,
                "author_date": c.author_date,
                "branch": c.branch,
                "html_url": c.html_url,
            }
            for c in commits
        ],
        "pull_requests": [
            {
                "id": p.id,
                "number": p.number,
                "title": p.title,
                "state": p.state,
                "is_merged": p.is_merged,
                "author_username": p.author_username,
                "source_branch": p.source_branch,
                "target_branch": p.target_branch,
                "html_url": p.html_url,
                "github_updated_at": p.github_updated_at,
            }
            for p in prs
        ],
        "issues": [
            {
                "id": i.id,
                "number": i.number,
                "title": i.title,
                "state": i.state,
                "author_username": i.author_username,
                "labels": i.labels or [],
                "html_url": i.html_url,
                "github_updated_at": i.github_updated_at,
            }
            for i in issues
        ],
        "workflow_runs": [
            {
                "id": r.id,
                "workflow_name": r.workflow_name,
                "run_number": r.run_number,
                "status": r.status,
                "conclusion": r.conclusion,
                "branch": r.branch,
                "html_url": r.html_url,
                "github_created_at": r.github_created_at,
            }
            for r in runs
        ],
        "releases": [
            {
                "id": rel.id,
                "tag_name": rel.tag_name,
                "name": rel.name,
                "is_prerelease": rel.is_prerelease,
                "published_at": rel.published_at,
                "html_url": rel.html_url,
            }
            for rel in releases
        ],
    }
