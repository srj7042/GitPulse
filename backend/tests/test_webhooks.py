import json

from app.models.db_models import ActivityEvent, Commit, Notification, PullRequest, Repository, WorkflowRun
from tests.conftest import sign_webhook_payload


def test_webhook_rejects_invalid_signature(client, test_settings):
    body = json.dumps({"action": "opened"}).encode("utf-8")
    resp = client.post(
        "/api/webhooks/github",
        content=body,
        headers={
            "X-Hub-Signature-256": "sha256=invalid",
            "X-GitHub-Event": "push",
            "X-GitHub-Delivery": "deliv-1",
        },
    )
    assert resp.status_code == 401


def test_webhook_push_and_deduplication(client, db_session, active_installation, test_settings):
    payload = {
        "ref": "refs/heads/main",
        "after": "abc1234567890",
        "installation": {"id": active_installation.installation_id},
        "sender": {"login": "octodev", "avatar_url": "https://example.com/a.png"},
        "repository": {
            "id": 1001,
            "name": "gitpulse-core",
            "full_name": "octodev/gitpulse-core",
            "owner": {"login": "octodev"},
            "private": True,
            "default_branch": "main",
            "html_url": "https://github.com/octodev/gitpulse-core",
        },
        "head_commit": {"message": "feat: real-time webhook"},
        "commits": [
            {
                "id": "abc1234567890",
                "message": "feat: real-time webhook",
                "timestamp": "2026-12-01T10:00:00Z",
                "author": {"name": "Octo Dev", "email": "octo@example.com", "username": "octodev"},
                "committer": {"name": "Octo Dev", "email": "octo@example.com", "username": "octodev"},
                "added": ["main.py"],
                "modified": [],
                "removed": [],
                "url": "https://github.com/octodev/gitpulse-core/commit/abc1234567890",
            }
        ],
    }
    body = json.dumps(payload).encode("utf-8")
    sig = sign_webhook_payload(body, test_settings.github_webhook_secret)
    headers = {
        "X-Hub-Signature-256": sig,
        "X-GitHub-Event": "push",
        "X-GitHub-Delivery": "delivery-push-001",
    }

    r1 = client.post("/api/webhooks/github", content=body, headers=headers)
    assert r1.status_code == 200
    assert r1.json()["status"] == "processed"

    # Duplicate delivery must be ignored idempotently
    r2 = client.post("/api/webhooks/github", content=body, headers=headers)
    assert r2.status_code == 200
    assert r2.json()["status"] == "duplicate"

    assert db_session.query(ActivityEvent).count() == 1
    assert db_session.query(Commit).count() == 1
    repo = db_session.query(Repository).first()
    assert repo is not None
    assert repo.is_private is True


def test_webhook_pr_and_workflow_failure_notifications(client, db_session, active_installation, test_settings):
    pr_payload = {
        "action": "opened",
        "installation": {"id": active_installation.installation_id},
        "sender": {"login": "octodev"},
        "repository": {
            "id": 1002,
            "name": "api-service",
            "full_name": "octodev/api-service",
            "owner": {"login": "octodev"},
            "private": False,
            "html_url": "https://github.com/octodev/api-service",
        },
        "pull_request": {
            "id": 5001,
            "number": 42,
            "title": "Add webhook verification",
            "state": "open",
            "draft": False,
            "merged": False,
            "user": {"login": "octodev"},
            "head": {"ref": "feat/webhooks"},
            "base": {"ref": "main"},
            "additions": 120,
            "deletions": 10,
            "changed_files": 3,
            "html_url": "https://github.com/octodev/api-service/pull/42",
            "created_at": "2026-12-01T09:00:00Z",
            "updated_at": "2026-12-01T09:05:00Z",
        },
    }
    body1 = json.dumps(pr_payload).encode("utf-8")
    r1 = client.post(
        "/api/webhooks/github",
        content=body1,
        headers={
            "X-Hub-Signature-256": sign_webhook_payload(body1, test_settings.github_webhook_secret),
            "X-GitHub-Event": "pull_request",
            "X-GitHub-Delivery": "delivery-pr-42",
        },
    )
    assert r1.status_code == 200
    assert db_session.query(PullRequest).filter(PullRequest.number == 42).count() == 1

    wf_payload = {
        "action": "completed",
        "installation": {"id": active_installation.installation_id},
        "sender": {"login": "octodev"},
        "repository": pr_payload["repository"],
        "workflow_run": {
            "id": 8881,
            "name": "CI Pipeline",
            "run_number": 19,
            "event": "push",
            "head_branch": "main",
            "head_sha": "abc123",
            "status": "completed",
            "conclusion": "failure",
            "html_url": "https://github.com/octodev/api-service/actions/runs/8881",
            "created_at": "2026-12-01T09:10:00Z",
            "run_started_at": "2026-12-01T09:10:05Z",
            "updated_at": "2026-12-01T09:12:05Z",
        },
    }
    body2 = json.dumps(wf_payload).encode("utf-8")
    r2 = client.post(
        "/api/webhooks/github",
        content=body2,
        headers={
            "X-Hub-Signature-256": sign_webhook_payload(body2, test_settings.github_webhook_secret),
            "X-GitHub-Event": "workflow_run",
            "X-GitHub-Delivery": "delivery-wf-8881",
        },
    )
    assert r2.status_code == 200
    run = db_session.query(WorkflowRun).filter(WorkflowRun.github_run_id == 8881).first()
    assert run is not None
    assert run.conclusion == "failure"
    assert run.duration_seconds == 120

    notifs = db_session.query(Notification).all()
    types = {n.notification_type for n in notifs}
    assert "new_pr" in types
    assert "failed_workflow" in types
