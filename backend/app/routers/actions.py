from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import get_db
from app.models.db_models import GitHubInstallation, Repository, WorkflowJob, WorkflowRun
from app.models.schemas import WorkflowJobOut, WorkflowRunOut
from app.security import TokenCipher, get_cipher, get_current_user_id
from app.services.github_app import GitHubAPIError, GitHubAppClient
from app.services.sync_engine import get_valid_installation_token

router = APIRouter(prefix="/api/actions", tags=["actions"])


@router.get("/runs", response_model=List[WorkflowRunOut])
def list_workflow_runs(
    repo_id: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default="all"),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    q = (
        db.query(WorkflowRun, Repository)
        .join(Repository, WorkflowRun.repository_id == Repository.id)
        .filter(WorkflowRun.user_id == user_id, Repository.is_accessible.is_(True))
    )
    if repo_id:
        q = q.filter(WorkflowRun.repository_id == repo_id)

    if status_filter and status_filter != "all":
        if status_filter in ("success", "failure", "cancelled"):
            q = q.filter(WorkflowRun.conclusion == status_filter)
        elif status_filter == "running":
            q = q.filter(WorkflowRun.status == "in_progress")
        elif status_filter == "queued":
            q = q.filter(WorkflowRun.status == "queued")

    rows = q.order_by(WorkflowRun.github_created_at.desc()).limit(150).all()
    run_ids = [run.id for run, _ in rows]
    jobs_by_run = {}
    if run_ids:
        for job in db.query(WorkflowJob).filter(WorkflowJob.workflow_run_id.in_(run_ids)).all():
            jobs_by_run.setdefault(job.workflow_run_id, []).append(
                WorkflowJobOut(
                    id=job.id,
                    github_job_id=job.github_job_id,
                    name=job.name,
                    status=job.status,
                    conclusion=job.conclusion,
                    started_at=job.started_at,
                    completed_at=job.completed_at,
                    html_url=job.html_url,
                )
            )

    return [
        WorkflowRunOut(
            id=run.id,
            repository_id=repo.id,
            repository_name=repo.name,
            repository_full_name=repo.full_name,
            github_run_id=run.github_run_id,
            workflow_name=run.workflow_name,
            run_number=run.run_number,
            event=run.event,
            branch=run.branch,
            head_sha=run.head_sha,
            status=run.status,
            conclusion=run.conclusion,
            actor_username=run.actor_username,
            html_url=run.html_url,
            started_at=run.started_at,
            completed_at=run.completed_at,
            duration_seconds=run.duration_seconds,
            github_created_at=run.github_created_at,
            jobs=jobs_by_run.get(run.id, []),
        )
        for run, repo in rows
    ]


@router.post("/runs/{run_id}/rerun")
async def rerun_failed_workflow(
    run_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    cipher: TokenCipher = Depends(get_cipher),
):
    row = (
        db.query(WorkflowRun, Repository)
        .join(Repository, WorkflowRun.repository_id == Repository.id)
        .filter(WorkflowRun.id == run_id, WorkflowRun.user_id == user_id, Repository.is_accessible.is_(True))
        .first()
    )
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow run not found")
    run, repo = row
    installation = db.query(GitHubInstallation).filter(GitHubInstallation.id == repo.installation_id).first()
    if not installation or installation.status != "active":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="GitHub installation is not active")

    gh_client = GitHubAppClient(settings)
    try:
        token = await get_valid_installation_token(db, installation, gh_client, cipher)
        await gh_client.rerun_failed_jobs(token, repo.full_name, run.github_run_id)
        run.status = "queued"
        run.conclusion = None
        db.commit()
        return {"status": "rerun_requested", "run_id": run.id}
    except GitHubAPIError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc))
