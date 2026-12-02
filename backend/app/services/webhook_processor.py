from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models.db_models import (
    ActivityEvent,
    Branch,
    Commit,
    GitHubInstallation,
    Issue,
    Notification,
    PullRequest,
    PullRequestReview,
    Release,
    Repository,
    WorkflowRun,
)
from app.services.sync_engine import parse_dt, utcnow


def _create_notification_idempotent(
    db: Session,
    user_id: str,
    repo_id: Optional[str],
    notification_type: str,
    title: str,
    message: Optional[str],
    html_url: Optional[str],
    dedup_key: str,
) -> None:
    existing = db.query(Notification).filter(Notification.dedup_key == dedup_key).first()
    if existing:
        return
    db.add(
        Notification(
            user_id=user_id,
            repository_id=repo_id,
            notification_type=notification_type,
            title=title,
            message=message,
            html_url=html_url,
            dedup_key=dedup_key,
        )
    )


def _record_activity(
    db: Session,
    user_id: str,
    repo_id: Optional[str],
    delivery_id: str,
    event_type: str,
    action: Optional[str],
    actor_username: Optional[str],
    actor_avatar_url: Optional[str],
    title: str,
    summary: Optional[str],
    html_url: Optional[str],
    occurred_at: datetime,
    meta: Optional[Dict[str, Any]] = None,
) -> None:
    db.add(
        ActivityEvent(
            user_id=user_id,
            repository_id=repo_id,
            delivery_id=delivery_id,
            event_type=event_type,
            action=action,
            actor_username=actor_username,
            actor_avatar_url=actor_avatar_url,
            title=title,
            summary=summary,
            html_url=html_url,
            payload_meta=meta or {},
            is_verified_webhook=True,
            occurred_at=occurred_at,
        )
    )


def process_webhook_event(
    db: Session,
    event_type: str,
    delivery_id: str,
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    """Process a signature-verified GitHub webhook idempotently."""
    # 1. Deduplicate by X-GitHub-Delivery
    if delivery_id:
        already_processed = (
            db.query(ActivityEvent)
            .filter(ActivityEvent.delivery_id == delivery_id)
            .first()
        )
        if already_processed:
            return {"status": "duplicate", "delivery_id": delivery_id}

    installation_id = (payload.get("installation") or {}).get("id")
    if not installation_id:
        return {"status": "ignored", "reason": "no_installation_id"}

    installation = (
        db.query(GitHubInstallation)
        .filter(GitHubInstallation.installation_id == installation_id)
        .first()
    )
    if not installation:
        return {"status": "ignored", "reason": "unknown_installation"}

    user_id = installation.user_id
    sender = payload.get("sender") or {}
    actor_username = sender.get("login")
    actor_avatar = sender.get("avatar_url")
    action = payload.get("action")

    # Handle installation lifecycle events
    if event_type == "installation":
        if action in ("deleted", "suspend"):
            installation.status = "revoked" if action == "deleted" else "suspended"
            for r in db.query(Repository).filter(Repository.installation_id == installation.id).all():
                r.is_accessible = False
        elif action in ("created", "unsuspend"):
            installation.status = "active"
        db.commit()
        return {"status": "processed", "event": event_type, "action": action}

    if event_type == "installation_repositories":
        for removed in payload.get("repositories_removed", []):
            r = (
                db.query(Repository)
                .filter(Repository.user_id == user_id, Repository.github_repo_id == removed["id"])
                .first()
            )
            if r:
                r.is_accessible = False
        db.commit()
        return {"status": "processed", "event": event_type, "action": action}

    # Repository-scoped events
    raw_repo = payload.get("repository")
    if not raw_repo:
        return {"status": "ignored", "reason": "no_repository"}

    repo = (
        db.query(Repository)
        .filter(Repository.user_id == user_id, Repository.github_repo_id == raw_repo["id"])
        .first()
    )
    if not repo:
        repo = Repository(
            user_id=user_id,
            installation_id=installation.id,
            github_repo_id=raw_repo["id"],
            name=raw_repo["name"],
            full_name=raw_repo["full_name"],
            owner_login=(raw_repo.get("owner") or {}).get("login", ""),
            description=raw_repo.get("description"),
            is_private=bool(raw_repo.get("private", False)),
            visibility="private" if raw_repo.get("private") else "public",
            language=raw_repo.get("language"),
            default_branch=raw_repo.get("default_branch") or "main",
            html_url=raw_repo["html_url"],
            is_accessible=True,
        )
        db.add(repo)
        db.flush()

    now = utcnow()

    if event_type == "push":
        ref = payload.get("ref", "")
        branch_name = ref.replace("refs/heads/", "") if ref.startswith("refs/heads/") else ref
        commits_list = payload.get("commits", [])
        head_commit = payload.get("head_commit") or {}
        pushed_at = now

        if payload.get("after") and not payload.get("deleted"):
            b_row = db.query(Branch).filter(Branch.repository_id == repo.id, Branch.name == branch_name).first()
            if b_row:
                b_row.head_sha = payload["after"]
            else:
                db.add(Branch(user_id=user_id, repository_id=repo.id, name=branch_name, head_sha=payload["after"]))

        for c in commits_list:
            sha = c["id"]
            existing_c = db.query(Commit).filter(Commit.repository_id == repo.id, Commit.sha == sha).first()
            if existing_c:
                existing_c.pushed_at = existing_c.pushed_at or pushed_at
                if not existing_c.branch:
                    existing_c.branch = branch_name
            else:
                c_author = c.get("author") or {}
                c_committer = c.get("committer") or c_author
                ts = parse_dt(c.get("timestamp")) or now
                db.add(
                    Commit(
                        user_id=user_id,
                        repository_id=repo.id,
                        sha=sha,
                        message=c.get("message", ""),
                        branch=branch_name,
                        author_name=c_author.get("name") or "Unknown",
                        author_email=c_author.get("email"),
                        author_github_username=c_author.get("username") or actor_username,
                        author_avatar_url=actor_avatar,
                        committer_name=c_committer.get("name") or c_author.get("name") or "Unknown",
                        committer_email=c_committer.get("email"),
                        committer_github_username=c_committer.get("username") or actor_username,
                        author_date=ts,
                        committer_date=ts,
                        pushed_at=pushed_at,
                        files_changed=len(c.get("added", [])) + len(c.get("modified", [])) + len(c.get("removed", [])),
                        html_url=c.get("url") or f"{repo.html_url}/commit/{sha}",
                    )
                )

        repo.pushed_at = pushed_at
        _record_activity(
            db,
            user_id,
            repo.id,
            delivery_id,
            "push",
            "pushed",
            actor_username,
            actor_avatar,
            f"Pushed {len(commits_list)} commit(s) to {repo.full_name}:{branch_name}",
            head_commit.get("message"),
            payload.get("compare") or repo.html_url,
            pushed_at,
            {"branch": branch_name, "commit_count": len(commits_list)},
        )

    elif event_type == "pull_request":
        pr_data = payload.get("pull_request") or {}
        number = pr_data["number"]
        updated_at = parse_dt(pr_data.get("updated_at")) or now
        pr_row = db.query(PullRequest).filter(PullRequest.repository_id == repo.id, PullRequest.number == number).first()

        # Ordering safeguard: skip stale updates
        if pr_row and pr_row.github_updated_at:
            existing_upd = pr_row.github_updated_at
            if existing_upd.tzinfo is None:
                existing_upd = existing_upd.replace(tzinfo=timezone.utc)
            if existing_upd > updated_at:
                return {"status": "stale_ignored", "delivery_id": delivery_id}

        merged_at = parse_dt(pr_data.get("merged_at"))
        is_merged = bool(merged_at or pr_data.get("merged"))
        if not pr_row:
            pr_row = PullRequest(
                user_id=user_id,
                repository_id=repo.id,
                github_pr_id=pr_data["id"],
                number=number,
                title=pr_data["title"],
                state=pr_data["state"],
                author_username=(pr_data.get("user") or {}).get("login", actor_username or "unknown"),
                source_branch=(pr_data.get("head") or {}).get("ref", ""),
                target_branch=(pr_data.get("base") or {}).get("ref", ""),
                html_url=pr_data["html_url"],
                github_created_at=parse_dt(pr_data.get("created_at")) or now,
                github_updated_at=updated_at,
            )
            db.add(pr_row)

        pr_row.title = pr_data["title"]
        pr_row.body = pr_data.get("body")
        pr_row.state = pr_data["state"]
        pr_row.is_draft = bool(pr_data.get("draft", False))
        pr_row.is_merged = is_merged
        pr_row.author_avatar_url = (pr_data.get("user") or {}).get("avatar_url")
        pr_row.requested_reviewers = [r["login"] for r in (pr_data.get("requested_reviewers") or []) if "login" in r]
        pr_row.additions = pr_data.get("additions", pr_row.additions)
        pr_row.deletions = pr_data.get("deletions", pr_row.deletions)
        pr_row.changed_files = pr_data.get("changed_files", pr_row.changed_files)
        pr_row.mergeable = pr_data.get("mergeable")
        pr_row.mergeable_state = pr_data.get("mergeable_state")
        pr_row.github_updated_at = updated_at
        pr_row.merged_at = merged_at
        pr_row.closed_at = parse_dt(pr_data.get("closed_at"))

        effective_action = "merged" if (action == "closed" and is_merged) else action
        _record_activity(
            db,
            user_id,
            repo.id,
            delivery_id,
            "pull_request",
            effective_action,
            actor_username,
            actor_avatar,
            f"PR #{number} {effective_action}: {pr_data['title']}",
            f"{repo.full_name} ({pr_row.source_branch} -> {pr_row.target_branch})",
            pr_data["html_url"],
            updated_at,
        )

        if action == "opened":
            _create_notification_idempotent(
                db, user_id, repo.id, "new_pr",
                f"New PR #{number} in {repo.name}",
                pr_data["title"], pr_data["html_url"],
                f"pr-opened-{repo.id}-{number}",
            )
        elif action == "review_requested":
            _create_notification_idempotent(
                db, user_id, repo.id, "review_requested",
                f"Review requested on PR #{number} in {repo.name}",
                pr_data["title"], pr_data["html_url"],
                f"pr-review-req-{delivery_id}",
            )
        elif action == "closed" and is_merged:
            _create_notification_idempotent(
                db, user_id, repo.id, "pr_merged",
                f"PR #{number} merged in {repo.name}",
                pr_data["title"], pr_data["html_url"],
                f"pr-merged-{repo.id}-{number}",
            )

    elif event_type == "pull_request_review":
        pr_data = payload.get("pull_request") or {}
        rev_data = payload.get("review") or {}
        pr_row = db.query(PullRequest).filter(
            PullRequest.repository_id == repo.id, PullRequest.number == pr_data.get("number")
        ).first()
        if pr_row and rev_data:
            rev_state = rev_data.get("state", "COMMENTED")
            if rev_state.lower() == "approved":
                pr_row.review_status = "approved"
            elif rev_state.lower() == "changes_requested":
                pr_row.review_status = "changes_requested"
            existing_rev = db.query(PullRequestReview).filter(
                PullRequestReview.pull_request_id == pr_row.id,
                PullRequestReview.github_review_id == rev_data["id"],
            ).first()
            if not existing_rev:
                db.add(
                    PullRequestReview(
                        user_id=user_id,
                        pull_request_id=pr_row.id,
                        github_review_id=rev_data["id"],
                        reviewer_username=(rev_data.get("user") or {}).get("login", actor_username or "unknown"),
                        reviewer_avatar_url=(rev_data.get("user") or {}).get("avatar_url"),
                        state=rev_state,
                        body=rev_data.get("body"),
                        submitted_at=parse_dt(rev_data.get("submitted_at")) or now,
                    )
                )
        _record_activity(
            db,
            user_id,
            repo.id,
            delivery_id,
            "pull_request_review",
            action,
            actor_username,
            actor_avatar,
            f"Reviewed PR #{pr_data.get('number')} in {repo.full_name}",
            rev_data.get("state"),
            rev_data.get("html_url") or pr_data.get("html_url"),
            parse_dt(rev_data.get("submitted_at")) or now,
        )

    elif event_type == "issues":
        issue_data = payload.get("issue") or {}
        number = issue_data["number"]
        updated_at = parse_dt(issue_data.get("updated_at")) or now
        issue_row = db.query(Issue).filter(Issue.repository_id == repo.id, Issue.number == number).first()
        if not issue_row:
            issue_row = Issue(
                user_id=user_id,
                repository_id=repo.id,
                github_issue_id=issue_data["id"],
                number=number,
                title=issue_data["title"],
                state=issue_data["state"],
                author_username=(issue_data.get("user") or {}).get("login", actor_username or "unknown"),
                html_url=issue_data["html_url"],
                github_created_at=parse_dt(issue_data.get("created_at")) or now,
                github_updated_at=updated_at,
            )
            db.add(issue_row)
        issue_row.title = issue_data["title"]
        issue_row.body = issue_data.get("body")
        issue_row.state = issue_data["state"]
        issue_row.assignees = [a["login"] for a in (issue_data.get("assignees") or []) if "login" in a]
        issue_row.labels = [
            {"name": lb.get("name", ""), "color": lb.get("color", "71717a")}
            for lb in (issue_data.get("labels") or [])
        ]
        issue_row.github_updated_at = updated_at
        issue_row.closed_at = parse_dt(issue_data.get("closed_at"))

        _record_activity(
            db,
            user_id,
            repo.id,
            delivery_id,
            "issues",
            action,
            actor_username,
            actor_avatar,
            f"Issue #{number} {action}: {issue_data['title']}",
            repo.full_name,
            issue_data["html_url"],
            updated_at,
        )
        if action == "opened":
            _create_notification_idempotent(
                db, user_id, repo.id, "new_issue",
                f"New issue #{number} in {repo.name}",
                issue_data["title"], issue_data["html_url"],
                f"issue-opened-{repo.id}-{number}",
            )

    elif event_type == "issue_comment":
        issue_data = payload.get("issue") or {}
        comment_data = payload.get("comment") or {}
        _record_activity(
            db,
            user_id,
            repo.id,
            delivery_id,
            "issue_comment",
            action,
            actor_username,
            actor_avatar,
            f"Commented on #{issue_data.get('number')} in {repo.full_name}",
            (comment_data.get("body") or "")[:160],
            comment_data.get("html_url") or issue_data.get("html_url"),
            parse_dt(comment_data.get("created_at")) or now,
        )

    elif event_type == "workflow_run":
        run_data = payload.get("workflow_run") or {}
        gh_run_id = run_data["id"]
        updated_at = parse_dt(run_data.get("updated_at")) or now
        started = parse_dt(run_data.get("run_started_at") or run_data.get("created_at"))
        completed = updated_at if run_data.get("status") == "completed" else None
        duration = int((completed - started).total_seconds()) if completed and started and completed >= started else None

        run_row = db.query(WorkflowRun).filter(
            WorkflowRun.repository_id == repo.id, WorkflowRun.github_run_id == gh_run_id
        ).first()
        if not run_row:
            run_row = WorkflowRun(
                user_id=user_id,
                repository_id=repo.id,
                github_run_id=gh_run_id,
                workflow_name=run_data.get("name") or "Workflow",
                run_number=run_data.get("run_number", 0),
                event=run_data.get("event", "unknown"),
                status=run_data.get("status", "queued"),
                html_url=run_data["html_url"],
                github_created_at=parse_dt(run_data.get("created_at")) or now,
                github_updated_at=updated_at,
            )
            db.add(run_row)
        run_row.workflow_name = run_data.get("name") or run_row.workflow_name
        run_row.branch = run_data.get("head_branch")
        run_row.head_sha = run_data.get("head_sha")
        run_row.status = run_data.get("status", "queued")
        run_row.conclusion = run_data.get("conclusion")
        run_row.actor_username = actor_username
        run_row.started_at = started
        run_row.completed_at = completed
        run_row.duration_seconds = duration
        run_row.github_updated_at = updated_at

        conclusion = run_data.get("conclusion")
        _record_activity(
            db,
            user_id,
            repo.id,
            delivery_id,
            "workflow_run",
            conclusion or run_data.get("status"),
            actor_username,
            actor_avatar,
            f"Workflow '{run_row.workflow_name}' #{run_row.run_number} {conclusion or run_row.status}",
            f"{repo.full_name} ({run_row.branch or 'default'})",
            run_data["html_url"],
            updated_at,
        )
        if conclusion == "failure":
            _create_notification_idempotent(
                db, user_id, repo.id, "failed_workflow",
                f"Workflow failed: {run_row.workflow_name} (#{run_row.run_number})",
                f"{repo.full_name} on branch {run_row.branch or 'unknown'}",
                run_data["html_url"],
                f"workflow-fail-{repo.id}-{gh_run_id}",
            )

    elif event_type == "release":
        rel_data = payload.get("release") or {}
        rel_id = rel_data["id"]
        rel_row = db.query(Release).filter(
            Release.repository_id == repo.id, Release.github_release_id == rel_id
        ).first()
        if not rel_row:
            rel_row = Release(
                user_id=user_id,
                repository_id=repo.id,
                github_release_id=rel_id,
                tag_name=rel_data["tag_name"],
                html_url=rel_data["html_url"],
                github_created_at=parse_dt(rel_data.get("created_at")) or now,
            )
            db.add(rel_row)
        rel_row.tag_name = rel_data["tag_name"]
        rel_row.name = rel_data.get("name")
        rel_row.body = rel_data.get("body")
        rel_row.is_prerelease = bool(rel_data.get("prerelease", False))
        rel_row.is_draft = bool(rel_data.get("draft", False))
        rel_row.author_username = actor_username
        rel_row.published_at = parse_dt(rel_data.get("published_at"))

        _record_activity(
            db,
            user_id,
            repo.id,
            delivery_id,
            "release",
            action,
            actor_username,
            actor_avatar,
            f"Release {rel_data['tag_name']} {action} in {repo.full_name}",
            rel_data.get("name"),
            rel_data["html_url"],
            rel_row.published_at or now,
        )
        if action == "published":
            _create_notification_idempotent(
                db, user_id, repo.id, "new_release",
                f"New release {rel_data['tag_name']} in {repo.name}",
                rel_data.get("name") or rel_data["tag_name"],
                rel_data["html_url"],
                f"release-pub-{repo.id}-{rel_id}",
            )

    elif event_type in ("create", "delete"):
        ref_type = payload.get("ref_type")
        ref_name = payload.get("ref")
        if ref_type == "branch" and ref_name:
            if event_type == "delete":
                db.query(Branch).filter(Branch.repository_id == repo.id, Branch.name == ref_name).delete()
            _record_activity(
                db,
                user_id,
                repo.id,
                delivery_id,
                event_type,
                "created" if event_type == "create" else "deleted",
                actor_username,
                actor_avatar,
                f"Branch '{ref_name}' {'created' if event_type == 'create' else 'deleted'} in {repo.full_name}",
                None,
                repo.html_url,
                now,
            )
    else:
        return {"status": "ignored", "event": event_type}

    db.commit()
    return {"status": "processed", "event": event_type, "delivery_id": delivery_id}
