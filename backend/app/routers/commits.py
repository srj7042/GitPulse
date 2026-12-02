import math
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import get_db
from app.models.db_models import Commit, CommitFile, Repository
from app.models.schemas import (
    CommitDetailOut,
    CommitFileOut,
    CommitSummaryOut,
    PaginatedCommitsResponse,
)
from app.security import TokenCipher, get_cipher, get_current_user_id
from app.services.analytics import resolve_date_range
from app.services.github_app import GitHubAPIError, GitHubAppClient
from app.services.sync_engine import ensure_commit_details_synced

router = APIRouter(prefix="/api/commits", tags=["commits"])


def _to_summary(c: Commit, repo: Repository) -> CommitSummaryOut:
    return CommitSummaryOut(
        id=c.id,
        sha=c.sha,
        message=c.message,
        repository_id=repo.id,
        repository_name=repo.name,
        repository_full_name=repo.full_name,
        branch=c.branch,
        author_name=c.author_name,
        author_email=c.author_email,
        author_github_username=c.author_github_username,
        author_avatar_url=c.author_avatar_url,
        committer_name=c.committer_name,
        committer_email=c.committer_email,
        committer_github_username=c.committer_github_username,
        author_date=c.author_date,
        committer_date=c.committer_date,
        pushed_at=c.pushed_at,
        files_changed=c.files_changed,
        additions=c.additions,
        deletions=c.deletions,
        verification_verified=c.verification_verified,
        verification_reason=c.verification_reason,
        associated_pr_number=c.associated_pr_number,
        html_url=c.html_url,
    )


@router.get("", response_model=PaginatedCommitsResponse)
def list_commits(
    q: Optional[str] = Query(default=None, max_length=200),
    repo_id: Optional[str] = Query(default=None),
    author: Optional[str] = Query(default=None, max_length=120),
    branch: Optional[str] = Query(default=None, max_length=120),
    date_preset: Optional[str] = Query(default="all"),
    start_date: Optional[datetime] = Query(default=None),
    end_date: Optional[datetime] = Query(default=None),
    sort: str = Query(default="newest", pattern="^(newest|oldest)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Commit, Repository)
        .join(Repository, Commit.repository_id == Repository.id)
        .filter(Commit.user_id == user_id, Repository.is_accessible.is_(True))
    )

    if repo_id:
        query = query.filter(Commit.repository_id == repo_id)
    if branch:
        query = query.filter(Commit.branch == branch)
    if author:
        like_author = f"%{author.strip()}%"
        query = query.filter(
            or_(
                Commit.author_name.ilike(like_author),
                Commit.author_github_username.ilike(like_author),
                Commit.committer_github_username.ilike(like_author),
            )
        )
    if q:
        like_q = f"%{q.strip()}%"
        query = query.filter(or_(Commit.message.ilike(like_q), Commit.sha.ilike(like_q)))

    start_dt, end_dt = resolve_date_range(date_preset, start_date, end_date)
    if start_dt:
        query = query.filter(Commit.author_date >= start_dt)
    if end_dt:
        query = query.filter(Commit.author_date <= end_dt)

    total = query.count()
    order_col = desc(Commit.author_date) if sort == "newest" else asc(Commit.author_date)
    rows = (
        query.order_by(order_col)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return PaginatedCommitsResponse(
        items=[_to_summary(c, r) for c, r in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)) if total else 1,
    )


@router.get("/{sha}", response_model=CommitDetailOut)
async def get_commit_detail(
    sha: str,
    repo_id: Optional[str] = Query(default=None),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    cipher: TokenCipher = Depends(get_cipher),
):
    q = (
        db.query(Commit, Repository)
        .join(Repository, Commit.repository_id == Repository.id)
        .filter(Commit.user_id == user_id, Commit.sha == sha, Repository.is_accessible.is_(True))
    )
    if repo_id:
        q = q.filter(Commit.repository_id == repo_id)
    row = q.first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Commit not found")

    commit, repo = row
    if not commit.details_synced and settings.github_configured:
        try:
            await ensure_commit_details_synced(db, commit, repo, GitHubAppClient(settings), cipher)
        except GitHubAPIError:
            pass

    files = db.query(CommitFile).filter(CommitFile.commit_id == commit.id).all()
    base = _to_summary(commit, repo)
    return CommitDetailOut(
        **base.model_dump(),
        parent_shas=commit.parent_shas or [],
        details_synced=commit.details_synced,
        files=[
            CommitFileOut(
                filename=f.filename,
                status=f.status,
                additions=f.additions,
                deletions=f.deletions,
                changes=f.changes,
                patch=f.patch,
                previous_filename=f.previous_filename,
            )
            for f in files
        ],
    )
