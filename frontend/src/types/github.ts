export interface UserProfile {
  id: string;
  github_user_id: number;
  github_username: string;
  name?: string | null;
  email?: string | null;
  avatar_url?: string | null;
}

export interface InstallationInfo {
  id: string;
  installation_id: number;
  account_login: string;
  account_type: string;
  account_avatar_url?: string | null;
  repository_selection: string;
  status: string;
  permissions: Record<string, string>;
}

export interface SyncStatus {
  state: string;
  phase?: string | null;
  repos_total: number;
  repos_synced: number;
  commits_synced: number;
  historical_complete: boolean;
  last_synced_at?: string | null;
  error_message?: string | null;
}

export interface AuthMeResponse {
  authenticated: boolean;
  github_configured: boolean;
  user?: UserProfile | null;
  installations: InstallationInfo[];
  sync_status?: SyncStatus | null;
}

export interface OverviewMetrics {
  total_repositories: number;
  total_commits: number;
  commits_this_week: number;
  commits_this_month: number;
  total_pull_requests: number;
  open_pull_requests: number;
  merged_pull_requests: number;
  open_issues: number;
  actions_success_rate: number | null;
  recent_workflow_failures: Array<{
    id: string;
    workflow_name: string;
    run_number: number;
    repository_name: string;
    repository_full_name: string;
    branch?: string | null;
    conclusion?: string | null;
    html_url: string;
    github_created_at: string;
  }>;
  has_data: boolean;
  historical_complete: boolean;
}

export interface CommitFile {
  filename: string;
  status: string;
  additions: number;
  deletions: number;
  changes: number;
  patch?: string | null;
  previous_filename?: string | null;
}

export interface CommitSummary {
  id: string;
  sha: string;
  message: string;
  repository_id: string;
  repository_name: string;
  repository_full_name: string;
  branch?: string | null;
  author_name: string;
  author_email?: string | null;
  author_github_username?: string | null;
  author_avatar_url?: string | null;
  committer_name: string;
  committer_email?: string | null;
  committer_github_username?: string | null;
  author_date: string;
  committer_date: string;
  pushed_at?: string | null;
  files_changed: number;
  additions: number;
  deletions: number;
  verification_verified: boolean;
  verification_reason?: string | null;
  associated_pr_number?: number | null;
  html_url: string;
}

export interface CommitDetail extends CommitSummary {
  parent_shas: string[];
  files: CommitFile[];
  details_synced: boolean;
}

export interface PaginatedCommits {
  items: CommitSummary[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface PullRequest {
  id: string;
  repository_id: string;
  repository_name: string;
  repository_full_name: string;
  number: number;
  title: string;
  body?: string | null;
  state: string;
  is_draft: boolean;
  is_merged: boolean;
  review_status: string;
  author_username: string;
  author_avatar_url?: string | null;
  requested_reviewers: string[];
  source_branch: string;
  target_branch: string;
  additions: number;
  deletions: number;
  changed_files: number;
  mergeable?: boolean | null;
  mergeable_state?: string | null;
  html_url: string;
  github_created_at: string;
  github_updated_at: string;
  merged_at?: string | null;
  closed_at?: string | null;
}

export interface WorkflowJob {
  id: string;
  github_job_id: number;
  name: string;
  status: string;
  conclusion?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  html_url?: string | null;
}

export interface WorkflowRun {
  id: string;
  repository_id: string;
  repository_name: string;
  repository_full_name: string;
  github_run_id: number;
  workflow_name: string;
  run_number: number;
  event: string;
  branch?: string | null;
  head_sha?: string | null;
  status: string;
  conclusion?: string | null;
  actor_username?: string | null;
  html_url: string;
  started_at?: string | null;
  completed_at?: string | null;
  duration_seconds?: number | null;
  github_created_at: string;
  jobs: WorkflowJob[];
}

export interface Repository {
  id: string;
  github_repo_id: number;
  name: string;
  full_name: string;
  owner_login: string;
  description?: string | null;
  is_private: boolean;
  visibility: string;
  language?: string | null;
  languages_breakdown: Record<string, number>;
  stargazers_count: number;
  forks_count: number;
  open_issues_count: number;
  open_prs_count: number;
  default_branch: string;
  html_url: string;
  pushed_at?: string | null;
  github_updated_at?: string | null;
  latest_commit?: CommitSummary | null;
}

export interface Issue {
  id: string;
  repository_id: string;
  repository_name: string;
  repository_full_name: string;
  number: number;
  title: string;
  body?: string | null;
  state: string;
  author_username: string;
  author_avatar_url?: string | null;
  assignees: string[];
  labels: Array<{ name: string; color: string }>;
  comments_count: number;
  html_url: string;
  github_created_at: string;
  github_updated_at: string;
  closed_at?: string | null;
}

export interface Release {
  id: string;
  repository_id: string;
  repository_name: string;
  repository_full_name: string;
  tag_name: string;
  name?: string | null;
  body?: string | null;
  is_prerelease: boolean;
  is_draft: boolean;
  author_username?: string | null;
  html_url: string;
  published_at?: string | null;
  github_created_at: string;
}

export interface ActivityEvent {
  id: string;
  repository_id?: string | null;
  repository_name?: string | null;
  event_type: string;
  action?: string | null;
  actor_username?: string | null;
  actor_avatar_url?: string | null;
  title: string;
  summary?: string | null;
  html_url?: string | null;
  is_verified_webhook: boolean;
  occurred_at: string;
}

export interface NotificationItem {
  id: string;
  repository_id?: string | null;
  notification_type: string;
  title: string;
  message?: string | null;
  html_url?: string | null;
  is_read: boolean;
  created_at: string;
}

export interface AnalyticsData {
  has_data: boolean;
  historical_complete: boolean;
  daily_commits: Array<{ date: string; count: number }>;
  weekly_commits: Array<{ week: string; count: number }>;
  monthly_commits: Array<{ month: string; count: number }>;
  most_active_repositories: Array<{ repository_id: string; name: string; full_name: string; commits: number }>;
  most_active_contributors: Array<{ contributor: string; commits: number }>;
  commits_by_weekday: Array<{ day: string; count: number }>;
  commits_by_hour: Array<{ hour: string; count: number }>;
  language_distribution: Array<{ language: string; bytes: number; percentage: number }>;
  pr_merge_rate: number | null;
  avg_pr_merge_hours: number | null;
  actions_breakdown: {
    success: number;
    failure: number;
    cancelled: number;
    other: number;
    success_rate: number | null;
  };
  contribution_heatmap: Array<{ date: string; count: number }>;
}
