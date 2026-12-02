from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.db_models import (
    Branch,
    Commit,
    CommitFile,
    GitHubInstallation,
    Issue,
    PullRequest,
    PullRequestReview,
    Release,
    Repository,
    SyncStatus,
    WorkflowJob,
    WorkflowRun,
)
from app.security import TokenCipher
from app.services.github_app import (
    GitHubAPIError,
    GitHubAppClient,
    GitHubInstallationRevokedError,
)


def parse_dt(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


async def get_valid_installation_token(
    db: Session,
    installation: GitHubInstallation,
    gh_client: GitHubAppClient,
    cipher: TokenCipher,
) -> str:
    now = utcnow()
    if installation.encrypted_access_token and installation.access_token_expires_at:
        exp = installation.access_token_expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp > now + timedelta(minutes=5):
            decrypted = cipher.decrypt(installation.encrypted_access_token)
            if decrypted:
                return decrypted

    try:
        token, expires_at = await gh_client.create_installation_access_token(installation.installation_id)
    except GitHubInstallationRevokedError:
        installation.status = "revoked"
        db.commit()
        raise

    installation.encrypted_access_token = cipher.encrypt(token)
    installation.access_token_expires_at = expires_at
    installation.status = "active"
    db.commit()
    return token


def _get_or_create_sync_status(db: Session, user_id: str) -> SyncStatus:
    status_row = db.query(SyncStatus).filter(SyncStatus.user_id == user_id).first()
    if not status_row:
        status_row = SyncStatus(user_id=user_id, state="idle")
        db.add(status_row)
        db.commit()
        db.refresh(status_row)
    return status_row


def upsert_commit_from_api(
    db: Session,
    user_id: str,
    repo: Repository,
    raw: Dict[str, Any],
    branch_name: Optional[str] = None,
    pushed_at: Optional[datetime] = None,
) -> Commit:
    sha = raw["sha"]
    commit_data = raw.get("commit", {})
    author_git = commit_data.get("author") or {}
    committer_git = commit_data.get("committer") or {}
    author_gh = raw.get("author") or {}
    committer_gh = raw.get("committer") or {}
    verification = commit_data.get("verification") or {}
    stats = raw.get("stats") or {}
    parents = [p["sha"] for p in raw.get("parents", []) if "sha" in p]

    existing = (
        db.query(Commit)
        .filter(Commit.repository_id == repo.id, Commit.sha == sha)
        .first()
    )

    author_dt = parse_dt(author_git.get("date")) or utcnow()
    committer_dt = parse_dt(committer_git.get("date")) or author_dt

    if existing:
        if branch_name and not existing.branch:
            existing.branch = branch_name
        if pushed_at and not existing.pushed_at:
            existing.pushed_at = pushed_at
        if stats:
            existing.additions = stats.get("additions", existing.additions)
            existing.deletions = stats.get("deletions", existing.deletions)
        if "files" in raw:
            existing.files_changed = len(raw["files"])
            existing.details_synced = True
        return existing

    commit = Commit(
        user_id=user_id,
        repository_id=repo.id,
        sha=sha,
        message=commit_data.get("message", ""),
        branch=branch_name or repo.default_branch,
        author_name=author_git.get("name") or "Unknown",
        author_email=author_git.get("email"),
        author_github_username=author_gh.get("login"),
        author_avatar_url=author_gh.get("avatar_url"),
        committer_name=committer_git.get("name") or author_git.get("name") or "Unknown",
        committer_email=committer_git.get("email"),
        committer_github_username=committer_gh.get("login"),
        author_date=author_dt,
        committer_date=committer_dt,
        pushed_at=pushed_at,
        parent_shas=parents,
        files_changed=len(raw.get("files", [])),
        additions=stats.get("additions", 0),
        deletions=stats.get("deletions", 0),
        verification_verified=bool(verification.get("verified", False)),
        verification_reason=verification.get("reason"),
        html_url=raw.get("html_url") or f"{repo.html_url}/commit/{sha}",
        details_synced="files" in raw,
    )
    db.add(commit)
    db.flush()

    if "files" in raw:
        sync_commit_files(db, user_id, commit, raw["files"])

    return commit


def sync_commit_files(
    db: Session,
    user_id: str,
    commit: Commit,
    files: List[Dict[str, Any]],
) -> None:
    commit.files_changed = len(files)
    commit.details_synced = True
    for f in files:
        filename = f.get("filename")
        if not filename:
            continue
        existing_file = (
            db.query(CommitFile)
            .filter(CommitFile.commit_id == commit.id, CommitFile.filename == filename)
            .first()
        )
        if existing_file:
            existing_file.status = f.get("status", "modified")
            existing_file.additions = f.get("additions", 0)
            existing_file.deletions = f.get("deletions", 0)
            existing_file.changes = f.get("changes", 0)
            existing_file.patch = f.get("patch")
            existing_file.previous_filename = f.get("previous_filename")
        else:
            db.add(
                CommitFile(
                    user_id=user_id,
                    commit_id=commit.id,
                    filename=filename,
                    status=f.get("status", "modified"),
                    additions=f.get("additions", 0),
                    deletions=f.get("deletions", 0),
                    changes=f.get("changes", 0),
                    patch=f.get("patch"),
                    previous_filename=f.get("previous_filename"),
                )
            )


async def ensure_commit_details_synced(
    db: Session,
    commit: Commit,
    repo: Repository,
    gh_client: GitHubAppClient,
    cipher: TokenCipher,
) -> None:
    if commit.details_synced:
        return
    installation = db.query(GitHubInstallation).filter(GitHubInstallation.id == repo.installation_id).first()
    if not installation or installation.status != "active":
        return
    token = await get_valid_installation_token(db, installation, gh_client, cipher)
    detail = await gh_client.get_commit_detail(token, repo.full_name, commit.sha)
    stats = detail.get("stats") or {}
    commit.additions = stats.get("additions", 0)
    commit.deletions = stats.get("deletions", 0)
    commit.parent_shas = [p["sha"] for p in detail.get("parents", []) if "sha" in p]
    sync_commit_files(db, commit.user_id, commit, detail.get("files", []))

    prs = await gh_client.get_commit_associated_prs(token, repo.full_name, commit.sha)
    if prs:
        commit.associated_pr_number = prs[0].get("number")
    db.commit()


def _compute_review_status(reviews: List[Dict[str, Any]]) -> str:
    if not reviews:
        return "pending"
    latest_by_user: Dict[str, str] = {}
    for rev in reviews:
        user = (rev.get("user") or {}).get("login")
        state = rev.get("state", "")
        if user and state in ("APPROVED", "CHANGES_REQUESTED", "COMMENTED", "DISMISSED"):
            latest_by_user[user] = state
    states = set(latest_by_user.values())
    if "CHANGES_REQUESTED" in states:
        return "changes_requested"
    if "APPROVED" in states:
        return "approved"
    if "COMMENTED" in states:
        return "commented"
    return "pending"


async def run_full_sync(
    db: Session,
    user_id: str,
    gh_client: GitHubAppClient,
    cipher: TokenCipher,
    incremental: bool = False,
) -> SyncStatus:
    sync_row = _get_or_create_sync_status(db, user_id)
    sync_row.state = "syncing"
    sync_row.phase = "discovering_repos"
    sync_row.error_message = None
    if not incremental:
        sync_row.historical_complete = False
    db.commit()

    since_dt: Optional[datetime] = None
    if incremental and sync_row.last_synced_at:
        last_dt = sync_row.last_synced_at
        if last_dt.tzinfo is None:
            last_dt = last_dt.replace(tzinfo=timezone.utc)
        since_dt = last_dt - timedelta(hours=1)

    try:
        installations = (
            db.query(GitHubInstallation)
            .filter(GitHubInstallation.user_id == user_id, GitHubInstallation.status == "active")
            .all()
        )
        if not installations:
            sync_row.state = "idle"
            sync_row.phase = None
            sync_row.repos_total = 0
            sync_row.repos_synced = 0
            db.commit()
            return sync_row

        discovered_repos: List[Repository] = []
        seen_github_repo_ids = set()

        for inst in installations:
            try:
                token = await get_valid_installation_token(db, inst, gh_client, cipher)
                raw_repos = await gh_client.list_installation_repositories(token)
            except GitHubInstallationRevokedError:
                continue

            for r in raw_repos:
                seen_github_repo_ids.add(r["id"])
                repo = (
                    db.query(Repository)
                    .filter(Repository.user_id == user_id, Repository.github_repo_id == r["id"])
                    .first()
                )
                if not repo:
                    repo = Repository(
                        user_id=user_id,
                        installation_id=inst.id,
                        github_repo_id=r["id"],
                        name=r["name"],
                        full_name=r["full_name"],
                        owner_login=r["owner"]["login"],
                        html_url=r["html_url"],
                    )
                    db.add(repo)

                repo.installation_id = inst.id
                repo.name = r["name"]
                repo.full_name = r["full_name"]
                repo.owner_login = r["owner"]["login"]
                repo.description = r.get("description")
                repo.is_private = bool(r.get("private", False))
                repo.visibility = r.get("visibility") or ("private" if repo.is_private else "public")
                repo.language = r.get("language")
                repo.stargazers_count = r.get("stargazers_count", 0)
                repo.forks_count = r.get("forks_count", 0)
                repo.open_issues_count = r.get("open_issues_count", 0)
                repo.default_branch = r.get("default_branch") or "main"
                repo.html_url = r["html_url"]
                repo.pushed_at = parse_dt(r.get("pushed_at"))
                repo.github_updated_at = parse_dt(r.get("updated_at"))
                repo.is_accessible = True
                db.flush()
                discovered_repos.append(repo)

        # Mark repositories no longer accessible by any active installation
        all_user_repos = db.query(Repository).filter(Repository.user_id == user_id).all()
        for existing_repo in all_user_repos:
            if existing_repo.github_repo_id not in seen_github_repo_ids:
                existing_repo.is_accessible = False

        sync_row.repos_total = len(discovered_repos)
        sync_row.repos_synced = 0
        sync_row.commits_synced = 0
        db.commit()

        for idx, repo in enumerate(discovered_repos):
            inst = db.query(GitHubInstallation).filter(GitHubInstallation.id == repo.installation_id).first()
            if not inst or inst.status != "active":
                continue
            token = await get_valid_installation_token(db, inst, gh_client, cipher)

            # 1. Languages
            try:
                repo.languages_breakdown = await gh_client.get_languages(token, repo.full_name)
            except GitHubAPIError:
                pass

            # 2. Branches
            sync_row.phase = f"syncing_branches:{repo.full_name}"
            db.commit()
            try:
                raw_branches = await gh_client.list_branches(token, repo.full_name)
                for b in raw_branches:
                    b_row = (
                        db.query(Branch)
                        .filter(Branch.repository_id == repo.id, Branch.name == b["name"])
                        .first()
                    )
                    head_sha = (b.get("commit") or {}).get("sha", "")
                    if not b_row:
                        db.add(
                            Branch(
                                user_id=user_id,
                                repository_id=repo.id,
                                name=b["name"],
                                head_sha=head_sha,
                                is_protected=bool(b.get("protected", False)),
                            )
                        )
                    else:
                        b_row.head_sha = head_sha
                        b_row.is_protected = bool(b.get("protected", False))
            except GitHubAPIError:
                pass

            # 3. Commits (paginated)
            sync_row.phase = f"syncing_commits:{repo.full_name}"
            db.commit()
            try:
                raw_commits = await gh_client.list_commits(
                    token,
                    repo.full_name,
                    sha=repo.default_branch,
                    since=since_dt,
                    max_pages=5 if not incremental else 2,
                )
                for c_idx, raw_c in enumerate(raw_commits):
                    c_obj = upsert_commit_from_api(db, user_id, repo, raw_c, branch_name=repo.default_branch)
                    sync_row.commits_synced += 1
                    # Sync full file/diff stats for the most recent 10 commits per repo during sync
                    if c_idx < 10 and not c_obj.details_synced:
                        try:
                            detail = await gh_client.get_commit_detail(token, repo.full_name, c_obj.sha)
                            stats = detail.get("stats") or {}
                            c_obj.additions = stats.get("additions", 0)
                            c_obj.deletions = stats.get("deletions", 0)
                            sync_commit_files(db, user_id, c_obj, detail.get("files", []))
                        except GitHubAPIError:
                            pass
            except GitHubAPIError:
                pass

            # 4. Pull Requests
            sync_row.phase = f"syncing_prs:{repo.full_name}"
            db.commit()
            try:
                raw_prs = await gh_client.list_pull_requests(token, repo.full_name, state="all", max_pages=3)
                for p_idx, raw_pr in enumerate(raw_prs):
                    pr_detail = raw_pr
                    if p_idx < 15:
                        try:
                            pr_detail = await gh_client.get_pull_request_detail(token, repo.full_name, raw_pr["number"])
                        except GitHubAPIError:
                            pass
                    reviews = []
                    if p_idx < 15:
                        try:
                            reviews = await gh_client.list_pull_request_reviews(token, repo.full_name, raw_pr["number"])
                        except GitHubAPIError:
                            pass

                    pr_row = (
                        db.query(PullRequest)
                        .filter(PullRequest.repository_id == repo.id, PullRequest.number == raw_pr["number"])
                        .first()
                    )
                    merged_at = parse_dt(pr_detail.get("merged_at"))
                    is_merged = bool(merged_at or pr_detail.get("merged"))
                    reviewers = [rev["login"] for rev in (pr_detail.get("requested_reviewers") or []) if "login" in rev]

                    if not pr_row:
                        pr_row = PullRequest(
                            user_id=user_id,
                            repository_id=repo.id,
                            github_pr_id=pr_detail["id"],
                            number=pr_detail["number"],
                            title=pr_detail["title"],
                            state=pr_detail["state"],
                            author_username=(pr_detail.get("user") or {}).get("login", "unknown"),
                            source_branch=(pr_detail.get("head") or {}).get("ref", ""),
                            target_branch=(pr_detail.get("base") or {}).get("ref", ""),
                            html_url=pr_detail["html_url"],
                            github_created_at=parse_dt(pr_detail["created_at"]) or utcnow(),
                            github_updated_at=parse_dt(pr_detail["updated_at"]) or utcnow(),
                        )
                        db.add(pr_row)

                    pr_row.title = pr_detail["title"]
                    pr_row.body = pr_detail.get("body")
                    pr_row.state = pr_detail["state"]
                    pr_row.is_draft = bool(pr_detail.get("draft", False))
                    pr_row.is_merged = is_merged
                    pr_row.review_status = _compute_review_status(reviews)
                    pr_row.author_username = (pr_detail.get("user") or {}).get("login", "unknown")
                    pr_row.author_avatar_url = (pr_detail.get("user") or {}).get("avatar_url")
                    pr_row.requested_reviewers = reviewers
                    pr_row.source_branch = (pr_detail.get("head") or {}).get("ref", "")
                    pr_row.target_branch = (pr_detail.get("base") or {}).get("ref", "")
                    pr_row.additions = pr_detail.get("additions", 0)
                    pr_row.deletions = pr_detail.get("deletions", 0)
                    pr_row.changed_files = pr_detail.get("changed_files", 0)
                    pr_row.mergeable = pr_detail.get("mergeable")
                    pr_row.mergeable_state = pr_detail.get("mergeable_state")
                    pr_row.github_updated_at = parse_dt(pr_detail["updated_at"]) or utcnow()
                    pr_row.merged_at = merged_at
                    pr_row.closed_at = parse_dt(pr_detail.get("closed_at"))
                    db.flush()

                    for rev in reviews:
                        rev_row = (
                            db.query(PullRequestReview)
                            .filter(
                                PullRequestReview.pull_request_id == pr_row.id,
                                PullRequestReview.github_review_id == rev["id"],
                            )
                            .first()
                        )
                        if not rev_row:
                            db.add(
                                PullRequestReview(
                                    user_id=user_id,
                                    pull_request_id=pr_row.id,
                                    github_review_id=rev["id"],
                                    reviewer_username=(rev.get("user") or {}).get("login", "unknown"),
                                    reviewer_avatar_url=(rev.get("user") or {}).get("avatar_url"),
                                    state=rev.get("state", "COMMENTED"),
                                    body=rev.get("body"),
                                    submitted_at=parse_dt(rev.get("submitted_at")) or utcnow(),
                                )
                            )
            except GitHubAPIError:
                pass

            # 5. Issues
            sync_row.phase = f"syncing_issues:{repo.full_name}"
            db.commit()
            try:
                raw_issues = await gh_client.list_issues(token, repo.full_name, state="all", max_pages=3)
                for raw_issue in raw_issues:
                    issue_row = (
                        db.query(Issue)
                        .filter(Issue.repository_id == repo.id, Issue.number == raw_issue["number"])
                        .first()
                    )
                    if not issue_row:
                        issue_row = Issue(
                            user_id=user_id,
                            repository_id=repo.id,
                            github_issue_id=raw_issue["id"],
                            number=raw_issue["number"],
                            title=raw_issue["title"],
                            state=raw_issue["state"],
                            author_username=(raw_issue.get("user") or {}).get("login", "unknown"),
                            html_url=raw_issue["html_url"],
                            github_created_at=parse_dt(raw_issue["created_at"]) or utcnow(),
                            github_updated_at=parse_dt(raw_issue["updated_at"]) or utcnow(),
                        )
                        db.add(issue_row)
                    issue_row.title = raw_issue["title"]
                    issue_row.body = raw_issue.get("body")
                    issue_row.state = raw_issue["state"]
                    issue_row.author_avatar_url = (raw_issue.get("user") or {}).get("avatar_url")
                    issue_row.assignees = [a["login"] for a in (raw_issue.get("assignees") or []) if "login" in a]
                    issue_row.labels = [
                        {"name": lb.get("name", ""), "color": lb.get("color", "71717a")}
                        for lb in (raw_issue.get("labels") or [])
                    ]
                    issue_row.comments_count = raw_issue.get("comments", 0)
                    issue_row.github_updated_at = parse_dt(raw_issue["updated_at"]) or utcnow()
                    issue_row.closed_at = parse_dt(raw_issue.get("closed_at"))
            except GitHubAPIError:
                pass

            # 6. Actions Workflow Runs + Jobs
            sync_row.phase = f"syncing_actions:{repo.full_name}"
            db.commit()
            try:
                raw_runs = await gh_client.list_workflow_runs(token, repo.full_name, max_pages=2)
                for r_idx, raw_run in enumerate(raw_runs):
                    run_row = (
                        db.query(WorkflowRun)
                        .filter(WorkflowRun.repository_id == repo.id, WorkflowRun.github_run_id == raw_run["id"])
                        .first()
                    )
                    started = parse_dt(raw_run.get("run_started_at") or raw_run.get("created_at"))
                    updated = parse_dt(raw_run.get("updated_at"))
                    completed = updated if raw_run.get("status") == "completed" else None
                    duration = (
                        int((completed - started).total_seconds())
                        if completed and started and completed >= started
                        else None
                    )
                    if not run_row:
                        run_row = WorkflowRun(
                            user_id=user_id,
                            repository_id=repo.id,
                            github_run_id=raw_run["id"],
                            workflow_name=raw_run.get("name") or "Workflow",
                            run_number=raw_run.get("run_number", 0),
                            event=raw_run.get("event", "unknown"),
                            status=raw_run.get("status", "queued"),
                            html_url=raw_run["html_url"],
                            github_created_at=parse_dt(raw_run.get("created_at")) or utcnow(),
                            github_updated_at=updated or utcnow(),
                        )
                        db.add(run_row)
                    run_row.workflow_name = raw_run.get("name") or run_row.workflow_name
                    run_row.branch = raw_run.get("head_branch")
                    run_row.head_sha = raw_run.get("head_sha")
                    run_row.status = raw_run.get("status", "queued")
                    run_row.conclusion = raw_run.get("conclusion")
                    run_row.actor_username = (raw_run.get("actor") or {}).get("login")
                    run_row.started_at = started
                    run_row.completed_at = completed
                    run_row.duration_seconds = duration
                    run_row.github_updated_at = updated or utcnow()
                    db.flush()

                    if r_idx < 10:
                        try:
                            raw_jobs = await gh_client.list_workflow_jobs(token, repo.full_name, raw_run["id"])
                            for raw_job in raw_jobs:
                                job_row = (
                                    db.query(WorkflowJob)
                                    .filter(
                                        WorkflowJob.workflow_run_id == run_row.id,
                                        WorkflowJob.github_job_id == raw_job["id"],
                                    )
                                    .first()
                                )
                                if not job_row:
                                    job_row = WorkflowJob(
                                        user_id=user_id,
                                        workflow_run_id=run_row.id,
                                        github_job_id=raw_job["id"],
                                        name=raw_job.get("name", "job"),
                                        status=raw_job.get("status", "queued"),
                                    )
                                    db.add(job_row)
                                job_row.status = raw_job.get("status", "queued")
                                job_row.conclusion = raw_job.get("conclusion")
                                job_row.started_at = parse_dt(raw_job.get("started_at"))
                                job_row.completed_at = parse_dt(raw_job.get("completed_at"))
                                job_row.html_url = raw_job.get("html_url")
                        except GitHubAPIError:
                            pass
            except GitHubAPIError:
                pass

            # 7. Releases
            sync_row.phase = f"syncing_releases:{repo.full_name}"
            db.commit()
            try:
                raw_releases = await gh_client.list_releases(token, repo.full_name)
                for raw_rel in raw_releases:
                    rel_row = (
                        db.query(Release)
                        .filter(Release.repository_id == repo.id, Release.github_release_id == raw_rel["id"])
                        .first()
                    )
                    if not rel_row:
                        rel_row = Release(
                            user_id=user_id,
                            repository_id=repo.id,
                            github_release_id=raw_rel["id"],
                            tag_name=raw_rel["tag_name"],
                            html_url=raw_rel["html_url"],
                            github_created_at=parse_dt(raw_rel.get("created_at")) or utcnow(),
                        )
                        db.add(rel_row)
                    rel_row.tag_name = raw_rel["tag_name"]
                    rel_row.name = raw_rel.get("name")
                    rel_row.body = raw_rel.get("body")
                    rel_row.is_prerelease = bool(raw_rel.get("prerelease", False))
                    rel_row.is_draft = bool(raw_rel.get("draft", False))
                    rel_row.author_username = (raw_rel.get("author") or {}).get("login")
                    rel_row.published_at = parse_dt(raw_rel.get("published_at"))
            except GitHubAPIError:
                pass

            sync_row.repos_synced = idx + 1
            db.commit()

        sync_row.state = "completed"
        sync_row.phase = "completed"
        sync_row.historical_complete = True
        sync_row.last_synced_at = utcnow()
        sync_row.error_message = None
        db.commit()
        return sync_row

    except Exception as exc:
        db.rollback()
        sync_row = _get_or_create_sync_status(db, user_id)
        sync_row.state = "failed"
        msg = str(exc).strip()
        sync_row.error_message = (f"{type(exc).__name__}: {msg}" if msg else type(exc).__name__)[:500]
        db.commit()
        raise
