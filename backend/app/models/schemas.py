from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class UserProfile(BaseModel):
    id: str
    github_user_id: int
    github_username: str
    name: Optional[str] = None
    email: Optional[str] = None
    avatar_url: Optional[str] = None


class InstallationInfo(BaseModel):
    id: str
    installation_id: int
    account_login: str
    account_type: str
    account_avatar_url: Optional[str] = None
    repository_selection: str
    status: str
    permissions: Dict[str, Any] = {}


class SyncStatusOut(BaseModel):
    state: str
    phase: Optional[str] = None
    repos_total: int = 0
    repos_synced: int = 0
    commits_synced: int = 0
    historical_complete: bool = False
    last_synced_at: Optional[datetime] = None
    error_message: Optional[str] = None


class AuthMeResponse(BaseModel):
    authenticated: bool
    github_configured: bool
    user: Optional[UserProfile] = None
    installations: List[InstallationInfo] = []
    sync_status: Optional[SyncStatusOut] = None


class OverviewMetrics(BaseModel):
    total_repositories: int
    total_commits: int
    commits_this_week: int
    commits_this_month: int
    total_pull_requests: int
    open_pull_requests: int
    merged_pull_requests: int
    open_issues: int
    actions_success_rate: Optional[float] = None
    recent_workflow_failures: List[Dict[str, Any]] = []
    has_data: bool = False
    historical_complete: bool = False


class CommitFileOut(BaseModel):
    filename: str
    status: str
    additions: int
    deletions: int
    changes: int
    patch: Optional[str] = None
    previous_filename: Optional[str] = None


class CommitSummaryOut(BaseModel):
    id: str
    sha: str
    message: str
    repository_id: str
    repository_name: str
    repository_full_name: str
    branch: Optional[str] = None
    author_name: str
    author_email: Optional[str] = None
    author_github_username: Optional[str] = None
    author_avatar_url: Optional[str] = None
    committer_name: str
    committer_email: Optional[str] = None
    committer_github_username: Optional[str] = None
    author_date: datetime
    committer_date: datetime
    pushed_at: Optional[datetime] = None
    files_changed: int
    additions: int
    deletions: int
    verification_verified: bool
    verification_reason: Optional[str] = None
    associated_pr_number: Optional[int] = None
    html_url: str


class CommitDetailOut(CommitSummaryOut):
    parent_shas: List[str] = []
    files: List[CommitFileOut] = []
    details_synced: bool = False


class PaginatedCommitsResponse(BaseModel):
    items: List[CommitSummaryOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class PullRequestOut(BaseModel):
    id: str
    repository_id: str
    repository_name: str
    repository_full_name: str
    number: int
    title: str
    body: Optional[str] = None
    state: str
    is_draft: bool
    is_merged: bool
    review_status: str
    author_username: str
    author_avatar_url: Optional[str] = None
    requested_reviewers: List[str] = []
    source_branch: str
    target_branch: str
    additions: int
    deletions: int
    changed_files: int
    mergeable: Optional[bool] = None
    mergeable_state: Optional[str] = None
    html_url: str
    github_created_at: datetime
    github_updated_at: datetime
    merged_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None


class WorkflowJobOut(BaseModel):
    id: str
    github_job_id: int
    name: str
    status: str
    conclusion: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    html_url: Optional[str] = None


class WorkflowRunOut(BaseModel):
    id: str
    repository_id: str
    repository_name: str
    repository_full_name: str
    github_run_id: int
    workflow_name: str
    run_number: int
    event: str
    branch: Optional[str] = None
    head_sha: Optional[str] = None
    status: str
    conclusion: Optional[str] = None
    actor_username: Optional[str] = None
    html_url: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    github_created_at: datetime
    jobs: List[WorkflowJobOut] = []


class RepositoryOut(BaseModel):
    id: str
    github_repo_id: int
    name: str
    full_name: str
    owner_login: str
    description: Optional[str] = None
    is_private: bool
    visibility: str
    language: Optional[str] = None
    languages_breakdown: Dict[str, int] = {}
    stargazers_count: int
    forks_count: int
    open_issues_count: int
    open_prs_count: int = 0
    default_branch: str
    html_url: str
    pushed_at: Optional[datetime] = None
    github_updated_at: Optional[datetime] = None
    latest_commit: Optional[CommitSummaryOut] = None


class IssueOut(BaseModel):
    id: str
    repository_id: str
    repository_name: str
    repository_full_name: str
    number: int
    title: str
    body: Optional[str] = None
    state: str
    author_username: str
    author_avatar_url: Optional[str] = None
    assignees: List[str] = []
    labels: List[Dict[str, Any]] = []
    comments_count: int
    html_url: str
    github_created_at: datetime
    github_updated_at: datetime
    closed_at: Optional[datetime] = None


class ReleaseOut(BaseModel):
    id: str
    repository_id: str
    repository_name: str
    repository_full_name: str
    tag_name: str
    name: Optional[str] = None
    body: Optional[str] = None
    is_prerelease: bool
    is_draft: bool
    author_username: Optional[str] = None
    html_url: str
    published_at: Optional[datetime] = None
    github_created_at: datetime


class ActivityEventOut(BaseModel):
    id: str
    repository_id: Optional[str] = None
    repository_name: Optional[str] = None
    event_type: str
    action: Optional[str] = None
    actor_username: Optional[str] = None
    actor_avatar_url: Optional[str] = None
    title: str
    summary: Optional[str] = None
    html_url: Optional[str] = None
    is_verified_webhook: bool
    occurred_at: datetime


class NotificationOut(BaseModel):
    id: str
    repository_id: Optional[str] = None
    notification_type: str
    title: str
    message: Optional[str] = None
    html_url: Optional[str] = None
    is_read: bool
    created_at: datetime
