import json
from pathlib import Path
from typing import Dict, Optional

import httpx
from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import SessionLocal, get_db
from app.models.db_models import GitHubInstallation, Repository, SyncStatus, User
from app.models.schemas import AuthMeResponse, InstallationInfo, SyncStatusOut, UserProfile
from app.security import (
    SESSION_COOKIE_NAME,
    TokenCipher,
    create_oauth_state,
    create_session_token,
    get_cipher,
    get_current_user_id,
    verify_oauth_state,
    verify_session_token,
)
from app.services.github_app import GitHubAPIError, GitHubAppClient
from app.services.sync_engine import run_full_sync

router = APIRouter(prefix="/api/auth", tags=["auth"])


class GitHubAppConfigureRequest(BaseModel):
    app_id: str = Field(..., min_length=1, max_length=32)
    app_slug: str = Field(default="", max_length=120)
    client_id: str = Field(..., min_length=1, max_length=120)
    client_secret: str = Field(..., min_length=1, max_length=255)
    private_key: str = Field(..., min_length=20)
    webhook_secret: str = Field(default="", max_length=255)


def _persist_github_env_and_reload(updates: Dict[str, str]) -> None:
    env_path = Path(__file__).resolve().parents[2] / ".env"
    existing_lines = []
    if env_path.is_file():
        existing_lines = env_path.read_text(encoding="utf-8").splitlines()

    remaining = dict(updates)
    new_lines = []
    for line in existing_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in line:
            new_lines.append(line)
            continue
        key = line.split("=", 1)[0].strip()
        if key in remaining:
            val = remaining.pop(key)
            new_lines.append(f"{key}={val}")
        else:
            new_lines.append(line)

    for key, val in remaining.items():
        new_lines.append(f"{key}={val}")

    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    get_settings.cache_clear()


@router.get("/github/manifest")
def get_github_manifest(settings: Settings = Depends(get_settings)):
    state = create_oauth_state(settings, {"flow": "manifest"})
    is_local = any(
        host in settings.backend_url
        for host in ("127.0.0.1", "localhost", "0.0.0.0")
    )
    manifest: Dict[str, object] = {
        "name": "GitPulse Command Center",
        "url": settings.frontend_url,
        "redirect_url": f"{settings.backend_url}/api/auth/github/manifest/callback",
        "callback_urls": [f"{settings.backend_url}/api/auth/github/callback"],
        "setup_url": f"{settings.backend_url}/api/auth/github/callback",
        "request_oauth_on_install": True,
        "public": False,
        "default_permissions": {
            "contents": "read",
            "issues": "read",
            "metadata": "read",
            "pull_requests": "read",
            "actions": "write",
        },
    }
    if not is_local:
        manifest["hook_attributes"] = {
            "url": f"{settings.backend_url}/api/webhooks/github",
            "active": True,
        }
        manifest["default_events"] = [
            "push",
            "pull_request",
            "pull_request_review",
            "issues",
            "issue_comment",
            "workflow_run",
            "release",
            "create",
            "delete",
        ]
    return {
        "action_url": f"https://github.com/settings/apps/new?state={state}",
        "manifest": json.dumps(manifest),
    }


@router.get("/github/manifest/callback")
async def github_manifest_callback(
    code: Optional[str] = Query(default=None),
    state: Optional[str] = Query(default=None),
    settings: Settings = Depends(get_settings),
):
    if not code:
        return RedirectResponse(url=f"{settings.frontend_url}/?error=missing_manifest_code")
    if state:
        verify_oauth_state(state, settings)

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            f"https://api.github.com/app-manifests/{code}/conversions",
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        if resp.status_code >= 400:
            return RedirectResponse(url=f"{settings.frontend_url}/?error=manifest_conversion_failed")
        data = resp.json()

    pem_escaped = (data.get("pem") or "").replace("\n", "\\n")
    _persist_github_env_and_reload(
        {
            "GITHUB_APP_ID": str(data["id"]),
            "GITHUB_APP_SLUG": data.get("slug", ""),
            "GITHUB_CLIENT_ID": data["client_id"],
            "GITHUB_CLIENT_SECRET": data["client_secret"],
            "GITHUB_PRIVATE_KEY": pem_escaped,
            "GITHUB_WEBHOOK_SECRET": data.get("webhook_secret") or "",
        }
    )

    fresh_settings = get_settings()
    gh_client = GitHubAppClient(fresh_settings)
    install_state = create_oauth_state(fresh_settings, {"flow": "install"})
    return RedirectResponse(
        url=gh_client.build_app_install_url(install_state),
        status_code=status.HTTP_302_FOUND,
    )


@router.post("/github/configure")
def configure_github_app(
    body: GitHubAppConfigureRequest,
    settings: Settings = Depends(get_settings),
):
    if settings.github_configured:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="GitHub App is already configured.",
        )
    if "BEGIN" not in body.private_key or "PRIVATE KEY" not in body.private_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PEM private key format.",
        )
    pem_escaped = body.private_key.strip().replace("\r\n", "\n").replace("\n", "\\n")
    _persist_github_env_and_reload(
        {
            "GITHUB_APP_ID": body.app_id.strip(),
            "GITHUB_APP_SLUG": body.app_slug.strip(),
            "GITHUB_CLIENT_ID": body.client_id.strip(),
            "GITHUB_CLIENT_SECRET": body.client_secret.strip(),
            "GITHUB_PRIVATE_KEY": pem_escaped,
            "GITHUB_WEBHOOK_SECRET": body.webhook_secret.strip(),
        }
    )
    return {"status": "configured", "github_configured": True}


async def _background_sync(user_id: str, settings: Settings, incremental: bool = False) -> None:
    db = SessionLocal()
    try:
        gh_client = GitHubAppClient(settings)
        cipher = TokenCipher(settings.get_encryption_key())
        await run_full_sync(db, user_id, gh_client, cipher, incremental=incremental)
    except Exception:
        pass
    finally:
        db.close()


@router.get("/github/login")
def github_login(settings: Settings = Depends(get_settings)):
    if not settings.github_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GitHub App is not configured on the server. Please set GITHUB_APP_ID, GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET, and GITHUB_PRIVATE_KEY.",
        )
    gh_client = GitHubAppClient(settings)
    state = create_oauth_state(settings)
    return {"url": gh_client.build_oauth_authorize_url(state)}


@router.get("/github/install")
def github_install(settings: Settings = Depends(get_settings)):
    if not settings.github_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GitHub App is not configured on the server.",
        )
    gh_client = GitHubAppClient(settings)
    state = create_oauth_state(settings, {"flow": "install"})
    return {"url": gh_client.build_app_install_url(state)}


@router.get("/github/callback")
async def github_callback(
    background_tasks: BackgroundTasks,
    code: Optional[str] = Query(default=None),
    state: Optional[str] = Query(default=None),
    installation_id: Optional[int] = Query(default=None),
    setup_action: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    cipher: TokenCipher = Depends(get_cipher),
):
    if not settings.github_configured:
        return RedirectResponse(url=f"{settings.frontend_url}/?error=github_not_configured")

    if state:
        verify_oauth_state(state, settings)

    if not code:
        if installation_id and setup_action in ("install", "update"):
            gh_client = GitHubAppClient(settings)
            redirect_state = create_oauth_state(settings, {"installation_id": installation_id})
            return RedirectResponse(url=gh_client.build_oauth_authorize_url(redirect_state))
        return RedirectResponse(url=f"{settings.frontend_url}/?error=missing_oauth_code")

    gh_client = GitHubAppClient(settings)
    try:
        token_data = await gh_client.exchange_code_for_user_token(code)
        user_token = token_data["access_token"]
        gh_user = await gh_client.get_authenticated_user(user_token)
        gh_installations = await gh_client.get_user_installations(user_token)
    except GitHubAPIError as exc:
        return RedirectResponse(url=f"{settings.frontend_url}/?error=oauth_failed")

    user = db.query(User).filter(User.github_user_id == gh_user["id"]).first()
    if not user:
        user = User(
            github_user_id=gh_user["id"],
            github_username=gh_user["login"],
            name=gh_user.get("name"),
            email=gh_user.get("email"),
            avatar_url=gh_user.get("avatar_url"),
        )
        db.add(user)
        db.flush()

    user.github_username = gh_user["login"]
    user.name = gh_user.get("name")
    user.email = gh_user.get("email")
    user.avatar_url = gh_user.get("avatar_url")
    user.encrypted_oauth_token = cipher.encrypt(user_token)

    seen_inst_ids = set()
    for inst in gh_installations:
        inst_id = inst["id"]
        seen_inst_ids.add(inst_id)
        account = inst.get("account") or {}
        inst_row = (
            db.query(GitHubInstallation)
            .filter(GitHubInstallation.installation_id == inst_id)
            .first()
        )
        if not inst_row:
            inst_row = GitHubInstallation(
                user_id=user.id,
                installation_id=inst_id,
                account_login=account.get("login", gh_user["login"]),
                account_type=account.get("type", "User"),
            )
            db.add(inst_row)
        inst_row.user_id = user.id
        inst_row.account_login = account.get("login", gh_user["login"])
        inst_row.account_type = account.get("type", "User")
        inst_row.account_avatar_url = account.get("avatar_url")
        inst_row.permissions = inst.get("permissions") or {}
        inst_row.repository_selection = inst.get("repository_selection", "all")
        inst_row.status = "suspended" if inst.get("suspended_at") else "active"

    # If user just installed via installation_id and GitHub hasn't reflected it in /user/installations yet
    if installation_id and installation_id not in seen_inst_ids:
        try:
            inst = await gh_client.get_installation(installation_id)
            account = inst.get("account") or {}
            inst_row = (
                db.query(GitHubInstallation)
                .filter(GitHubInstallation.installation_id == installation_id)
                .first()
            )
            if not inst_row:
                inst_row = GitHubInstallation(
                    user_id=user.id,
                    installation_id=installation_id,
                    account_login=account.get("login", gh_user["login"]),
                    account_type=account.get("type", "User"),
                    account_avatar_url=account.get("avatar_url"),
                    permissions=inst.get("permissions") or {},
                    repository_selection=inst.get("repository_selection", "all"),
                    status="active",
                )
                db.add(inst_row)
        except GitHubAPIError:
            pass

    db.commit()

    # Trigger initial sync if user has active installations
    active_count = (
        db.query(GitHubInstallation)
        .filter(GitHubInstallation.user_id == user.id, GitHubInstallation.status == "active")
        .count()
    )
    if active_count > 0:
        background_tasks.add_task(_background_sync, user.id, settings, False)

    session_jwt = create_session_token(user.id, user.github_username, settings)
    response = RedirectResponse(url=settings.frontend_url, status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_jwt,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.session_ttl_seconds,
        path="/",
    )
    return response


@router.get("/me", response_model=AuthMeResponse)
def get_me(
    gitpulse_session: Optional[str] = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    if not gitpulse_session:
        return AuthMeResponse(authenticated=False, github_configured=settings.github_configured)

    try:
        payload = verify_session_token(gitpulse_session, settings)
    except HTTPException:
        return AuthMeResponse(authenticated=False, github_configured=settings.github_configured)

    user = db.query(User).filter(User.id == str(payload["sub"])).first()
    if not user:
        return AuthMeResponse(authenticated=False, github_configured=settings.github_configured)

    installations = (
        db.query(GitHubInstallation)
        .filter(GitHubInstallation.user_id == user.id)
        .order_by(GitHubInstallation.created_at.desc())
        .all()
    )
    sync_row = db.query(SyncStatus).filter(SyncStatus.user_id == user.id).first()

    return AuthMeResponse(
        authenticated=True,
        github_configured=settings.github_configured,
        user=UserProfile(
            id=user.id,
            github_user_id=user.github_user_id,
            github_username=user.github_username,
            name=user.name,
            email=user.email,
            avatar_url=user.avatar_url,
        ),
        installations=[
            InstallationInfo(
                id=i.id,
                installation_id=i.installation_id,
                account_login=i.account_login,
                account_type=i.account_type,
                account_avatar_url=i.account_avatar_url,
                repository_selection=i.repository_selection,
                status=i.status,
                permissions=i.permissions or {},
            )
            for i in installations
        ],
        sync_status=SyncStatusOut(
            state=sync_row.state,
            phase=sync_row.phase,
            repos_total=sync_row.repos_total,
            repos_synced=sync_row.repos_synced,
            commits_synced=sync_row.commits_synced,
            historical_complete=sync_row.historical_complete,
            last_synced_at=sync_row.last_synced_at,
            error_message=sync_row.error_message,
        )
        if sync_row
        else None,
    )


@router.post("/disconnect")
def disconnect_github(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.encrypted_oauth_token = None
        for inst in db.query(GitHubInstallation).filter(GitHubInstallation.user_id == user_id).all():
            inst.status = "disconnected"
            inst.encrypted_access_token = None
            inst.access_token_expires_at = None
        for repo in db.query(Repository).filter(Repository.user_id == user_id).all():
            repo.is_accessible = False
        db.commit()

    from fastapi.responses import JSONResponse
    resp = JSONResponse({"status": "disconnected"})
    resp.delete_cookie(key=SESSION_COOKIE_NAME, path="/", samesite="lax", secure=settings.cookie_secure)
    return resp


@router.post("/logout")
def logout(settings: Settings = Depends(get_settings)):
    from fastapi.responses import JSONResponse
    resp = JSONResponse({"status": "logged_out"})
    resp.delete_cookie(key=SESSION_COOKIE_NAME, path="/", samesite="lax", secure=settings.cookie_secure)
    return resp
