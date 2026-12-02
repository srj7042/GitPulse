from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import SessionLocal, get_db
from app.models.db_models import GitHubInstallation, SyncStatus
from app.models.schemas import SyncStatusOut
from app.security import TokenCipher, get_current_user_id
from app.services.github_app import GitHubAppClient
from app.services.sync_engine import run_full_sync

router = APIRouter(prefix="/api/sync", tags=["sync"])


async def _run_sync_task(user_id: str, settings: Settings, incremental: bool) -> None:
    db = SessionLocal()
    try:
        gh_client = GitHubAppClient(settings)
        cipher = TokenCipher(settings.get_encryption_key())
        await run_full_sync(db, user_id, gh_client, cipher, incremental=incremental)
    except Exception:
        pass
    finally:
        db.close()


@router.get("/status", response_model=SyncStatusOut)
def get_sync_status(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    row = db.query(SyncStatus).filter(SyncStatus.user_id == user_id).first()
    if not row:
        return SyncStatusOut(state="idle")
    return SyncStatusOut(
        state=row.state,
        phase=row.phase,
        repos_total=row.repos_total,
        repos_synced=row.repos_synced,
        commits_synced=row.commits_synced,
        historical_complete=row.historical_complete,
        last_synced_at=row.last_synced_at,
        error_message=row.error_message,
    )


@router.post("/trigger")
def trigger_sync(
    background_tasks: BackgroundTasks,
    incremental: bool = True,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    if not settings.github_configured:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="GitHub App not configured")
    active = (
        db.query(GitHubInstallation)
        .filter(GitHubInstallation.user_id == user_id, GitHubInstallation.status == "active")
        .count()
    )
    if active == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active GitHub installation found")
    background_tasks.add_task(_run_sync_task, user_id, settings, incremental)
    return {"status": "sync_started", "incremental": incremental}


@router.post("/retry")
def retry_sync(
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    if not settings.github_configured:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="GitHub App not configured")
    background_tasks.add_task(_run_sync_task, user_id, settings, False)
    return {"status": "sync_retried"}
