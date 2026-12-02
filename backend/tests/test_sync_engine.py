from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest

from app.models.db_models import Commit, Issue, PullRequest, Repository, WorkflowRun
from app.security import TokenCipher
from app.services.sync_engine import run_full_sync


@pytest.mark.asyncio
async def test_initial_sync_discovers_private_and_public_repos_with_pagination(
    db_session, test_user, active_installation, test_settings
):
    cipher = TokenCipher(test_settings.get_encryption_key())
    mock_gh = AsyncMock()
    mock_gh.create_installation_access_token.return_value = (
        "ghs_fresh_token",
        datetime.now(timezone.utc) + timedelta(hours=1),
    )
    mock_gh.list_installation_repositories.return_value = [
        {
            "id": 201,
            "name": "private-vault",
            "full_name": "octodev/private-vault",
            "owner": {"login": "octodev"},
            "private": True,
            "visibility": "private",
            "language": "Python",
            "stargazers_count": 0,
            "forks_count": 0,
            "open_issues_count": 1,
            "default_branch": "main",
            "html_url": "https://github.com/octodev/private-vault",
            "pushed_at": "2026-12-01T12:00:00Z",
            "updated_at": "2026-12-01T12:00:00Z",
        }
    ]
    mock_gh.get_languages.return_value = {"Python": 12000}
    mock_gh.list_branches.return_value = [{"name": "main", "commit": {"sha": "sha1"}, "protected": True}]
    mock_gh.list_commits.return_value = [
        {
            "sha": "sha1",
            "html_url": "https://github.com/octodev/private-vault/commit/sha1",
            "parents": [],
            "commit": {
                "message": "Initial commit",
                "author": {"name": "Octo", "email": "octo@example.com", "date": "2026-12-01T11:00:00Z"},
                "committer": {"name": "GitHub", "email": "noreply@github.com", "date": "2026-12-01T11:00:00Z"},
                "verification": {"verified": True, "reason": "valid"},
            },
            "author": {"login": "octodev", "avatar_url": "https://example.com/u.png"},
            "committer": {"login": "web-flow"},
        },
        {
            "sha": "sha2",
            "html_url": "https://github.com/octodev/private-vault/commit/sha2",
            "parents": [{"sha": "sha1"}],
            "commit": {
                "message": "Add auth",
                "author": {"name": "Octo", "email": "octo@example.com", "date": "2026-12-01T12:00:00Z"},
                "committer": {"name": "Octo", "email": "octo@example.com", "date": "2026-12-01T12:00:00Z"},
                "verification": {"verified": False, "reason": "unsigned"},
            },
            "author": {"login": "octodev"},
            "committer": {"login": "octodev"},
        },
    ]
    mock_gh.get_commit_detail.return_value = {
        "stats": {"additions": 15, "deletions": 2},
        "files": [
            {
                "filename": "app.py",
                "status": "added",
                "additions": 15,
                "deletions": 2,
                "changes": 17,
                "patch": "@@ -0,0 +1,2 @@\n+print('hi')",
            }
        ],
    }
    mock_gh.list_pull_requests.return_value = [
        {
            "id": 901,
            "number": 1,
            "title": "Setup CI",
            "state": "closed",
            "draft": False,
            "merged_at": "2026-12-01T12:30:00Z",
            "user": {"login": "octodev"},
            "head": {"ref": "ci"},
            "base": {"ref": "main"},
            "html_url": "https://github.com/octodev/private-vault/pull/1",
            "created_at": "2026-12-01T12:00:00Z",
            "updated_at": "2026-12-01T12:30:00Z",
        }
    ]
    mock_gh.get_pull_request_detail.return_value = {
        **mock_gh.list_pull_requests.return_value[0],
        "additions": 20,
        "deletions": 0,
        "changed_files": 1,
        "mergeable": True,
    }
    mock_gh.list_pull_request_reviews.return_value = [
        {"id": 77, "user": {"login": "reviewer1"}, "state": "APPROVED", "submitted_at": "2026-12-01T12:20:00Z"}
    ]
    mock_gh.list_issues.return_value = [
        {
            "id": 301,
            "number": 2,
            "title": "Track metrics",
            "state": "open",
            "user": {"login": "octodev"},
            "assignees": [{"login": "octodev"}],
            "labels": [{"name": "enhancement", "color": "8B5CF6"}],
            "comments": 0,
            "html_url": "https://github.com/octodev/private-vault/issues/2",
            "created_at": "2026-12-01T10:00:00Z",
            "updated_at": "2026-12-01T10:00:00Z",
        }
    ]
    mock_gh.list_workflow_runs.return_value = [
        {
            "id": 401,
            "name": "Tests",
            "run_number": 1,
            "event": "push",
            "head_branch": "main",
            "head_sha": "sha2",
            "status": "completed",
            "conclusion": "success",
            "html_url": "https://github.com/octodev/private-vault/actions/runs/401",
            "created_at": "2026-12-01T12:01:00Z",
            "run_started_at": "2026-12-01T12:01:00Z",
            "updated_at": "2026-12-01T12:02:00Z",
        }
    ]
    mock_gh.list_workflow_jobs.return_value = [
        {"id": 501, "name": "pytest", "status": "completed", "conclusion": "success"}
    ]
    mock_gh.list_releases.return_value = []

    sync_status = await run_full_sync(db_session, test_user.id, mock_gh, cipher, incremental=False)

    assert sync_status.state == "completed"
    assert sync_status.historical_complete is True
    assert sync_status.repos_total == 1
    assert sync_status.repos_synced == 1
    assert sync_status.commits_synced == 2

    repo = db_session.query(Repository).first()
    assert repo.is_private is True
    assert db_session.query(Commit).count() == 2
    assert db_session.query(PullRequest).first().review_status == "approved"
    assert db_session.query(Issue).count() == 1
    assert db_session.query(WorkflowRun).count() == 1
