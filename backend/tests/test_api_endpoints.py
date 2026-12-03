from datetime import datetime, timezone

from app.config import Settings
from app.main import app
from app.models.db_models import Commit, GitHubInstallation, Repository


def test_empty_state_has_no_fake_data(auth_client):
    resp = auth_client.get("/api/dashboard/overview")
    assert resp.status_code == 200
    data = resp.json()
    assert data["has_data"] is False
    assert data["total_repositories"] == 0
    assert data["total_commits"] == 0
    assert data["total_pull_requests"] == 0
    assert data["actions_success_rate"] is None
    assert data["recent_workflow_failures"] == []


def test_unconfigured_github_shows_clear_setup_status(client, db_session):
    from app.config import get_settings

    unconfigured = Settings(_env_file=None, environment="test", database_url="sqlite:///:memory:")
    app.dependency_overrides[get_settings] = lambda: unconfigured

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["github_configured"] is False
    assert me.json()["authenticated"] is False

    login_resp = client.get("/api/auth/github/login")
    assert login_resp.status_code == 503
    assert "not configured" in login_resp.json()["detail"].lower()


def test_commit_explorer_pagination_and_author_vs_committer(
    auth_client, db_session, test_user, active_installation
):
    repo = Repository(
        user_id=test_user.id,
        installation_id=active_installation.id,
        github_repo_id=777,
        name="demo",
        full_name="octodev/demo",
        owner_login="octodev",
        html_url="https://github.com/octodev/demo",
        is_accessible=True,
    )
    db_session.add(repo)
    db_session.flush()

    for idx in range(30):
        db_session.add(
            Commit(
                user_id=test_user.id,
                repository_id=repo.id,
                sha=f"sha_{idx:04d}",
                message=f"Commit message {idx}",
                branch="main",
                author_name="Local Git User",
                author_github_username="octodev",
                committer_name="GitHub",
                committer_github_username="web-flow",
                author_date=datetime(2026, 12, 1, 10, idx % 60, tzinfo=timezone.utc),
                committer_date=datetime(2026, 12, 1, 10, idx % 60, tzinfo=timezone.utc),
                html_url=f"https://github.com/octodev/demo/commit/sha_{idx:04d}",
            )
        )
    db_session.commit()

    page1 = auth_client.get("/api/commits?page=1&page_size=25").json()
    assert page1["total"] == 30
    assert page1["total_pages"] == 2
    assert len(page1["items"]) == 25
    assert page1["items"][0]["author_name"] == "Local Git User"
    assert page1["items"][0]["committer_github_username"] == "web-flow"

    page2 = auth_client.get("/api/commits?page=2&page_size=25").json()
    assert len(page2["items"]) == 5


def test_disconnect_revokes_access_and_clears_session(
    auth_client, db_session, test_user, active_installation
):
    repo = Repository(
        user_id=test_user.id,
        installation_id=active_installation.id,
        github_repo_id=888,
        name="secret-repo",
        full_name="octodev/secret-repo",
        owner_login="octodev",
        is_private=True,
        html_url="https://github.com/octodev/secret-repo",
        is_accessible=True,
    )
    db_session.add(repo)
    db_session.commit()

    resp = auth_client.post("/api/auth/disconnect")
    assert resp.status_code == 200
    assert resp.json()["status"] == "disconnected"
    set_cookie = resp.headers.get("set-cookie", "")
    assert "gitpulse_session=" in set_cookie
    assert "Max-Age=0" in set_cookie

    db_session.refresh(active_installation)
    db_session.refresh(repo)
    assert active_installation.status == "disconnected"
    assert active_installation.encrypted_access_token is None
    assert repo.is_accessible is False

    # Even before cookie expiry, disconnected repos are inaccessible
    assert auth_client.get("/api/repositories").json() == []

    # Without session cookie, access is denied
    auth_client.cookies.clear()
    after = auth_client.get("/api/repositories")
    assert after.status_code == 401


def test_extension_download_returns_valid_zip(client):
    import io, zipfile

    resp = client.get("/api/extension/download")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        names = zf.namelist()
        assert "manifest.json" in names
        assert "popup.html" in names
        assert "background.js" in names
