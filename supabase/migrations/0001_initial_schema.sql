-- ============================================================================
-- GitPulse Initial PostgreSQL Schema & Supabase RLS / Realtime Migration
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ----------------------------------------------------------------------------
-- 1. USERS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    github_user_id BIGINT UNIQUE NOT NULL,
    github_username VARCHAR(255) NOT NULL,
    name VARCHAR(255),
    email VARCHAR(255),
    avatar_url TEXT,
    encrypted_oauth_token TEXT,
    oauth_token_expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_users_github_user_id ON users(github_user_id);

-- ----------------------------------------------------------------------------
-- 2. GITHUB INSTALLATIONS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS github_installations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    installation_id BIGINT UNIQUE NOT NULL,
    account_login VARCHAR(255) NOT NULL,
    account_type VARCHAR(50) NOT NULL, -- 'User' or 'Organization'
    account_avatar_url TEXT,
    permissions JSONB NOT NULL DEFAULT '{}'::jsonb,
    repository_selection VARCHAR(50) NOT NULL DEFAULT 'all', -- 'all' or 'selected'
    status VARCHAR(50) NOT NULL DEFAULT 'active', -- 'active', 'suspended', 'revoked', 'disconnected'
    encrypted_access_token TEXT,
    access_token_expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_installations_user_id ON github_installations(user_id);
CREATE INDEX IF NOT EXISTS idx_installations_installation_id ON github_installations(installation_id);

-- ----------------------------------------------------------------------------
-- 3. REPOSITORIES
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS repositories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    installation_id UUID NOT NULL REFERENCES github_installations(id) ON DELETE CASCADE,
    github_repo_id BIGINT NOT NULL,
    name VARCHAR(255) NOT NULL,
    full_name VARCHAR(512) NOT NULL,
    owner_login VARCHAR(255) NOT NULL,
    description TEXT,
    is_private BOOLEAN NOT NULL DEFAULT FALSE,
    visibility VARCHAR(50) NOT NULL DEFAULT 'public',
    language VARCHAR(100),
    languages_breakdown JSONB NOT NULL DEFAULT '{}'::jsonb,
    stargazers_count INTEGER NOT NULL DEFAULT 0,
    forks_count INTEGER NOT NULL DEFAULT 0,
    open_issues_count INTEGER NOT NULL DEFAULT 0,
    default_branch VARCHAR(255) NOT NULL DEFAULT 'main',
    html_url TEXT NOT NULL,
    pushed_at TIMESTAMPTZ,
    github_updated_at TIMESTAMPTZ,
    is_accessible BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, github_repo_id)
);

CREATE INDEX IF NOT EXISTS idx_repositories_user_id ON repositories(user_id);
CREATE INDEX IF NOT EXISTS idx_repositories_full_name ON repositories(full_name);

-- ----------------------------------------------------------------------------
-- 4. BRANCHES
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS branches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    repository_id UUID NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    head_sha VARCHAR(64) NOT NULL,
    is_protected BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(repository_id, name)
);

CREATE INDEX IF NOT EXISTS idx_branches_repository_id ON branches(repository_id);

-- ----------------------------------------------------------------------------
-- 5. COMMITS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS commits (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    repository_id UUID NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    sha VARCHAR(64) NOT NULL,
    message TEXT NOT NULL,
    branch VARCHAR(255),
    author_name VARCHAR(255) NOT NULL,
    author_email VARCHAR(255),
    author_github_username VARCHAR(255),
    author_avatar_url TEXT,
    committer_name VARCHAR(255) NOT NULL,
    committer_email VARCHAR(255),
    committer_github_username VARCHAR(255),
    author_date TIMESTAMPTZ NOT NULL,
    committer_date TIMESTAMPTZ NOT NULL,
    pushed_at TIMESTAMPTZ,
    parent_shas JSONB NOT NULL DEFAULT '[]'::jsonb,
    files_changed INTEGER NOT NULL DEFAULT 0,
    additions INTEGER NOT NULL DEFAULT 0,
    deletions INTEGER NOT NULL DEFAULT 0,
    verification_verified BOOLEAN NOT NULL DEFAULT FALSE,
    verification_reason VARCHAR(100),
    associated_pr_number INTEGER,
    html_url TEXT NOT NULL,
    details_synced BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(repository_id, sha)
);

CREATE INDEX IF NOT EXISTS idx_commits_user_author_date ON commits(user_id, author_date DESC);
CREATE INDEX IF NOT EXISTS idx_commits_repo_date ON commits(repository_id, author_date DESC);
CREATE INDEX IF NOT EXISTS idx_commits_sha ON commits(sha);
CREATE INDEX IF NOT EXISTS idx_commits_author_username ON commits(author_github_username);

-- ----------------------------------------------------------------------------
-- 6. COMMIT FILES
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS commit_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    commit_id UUID NOT NULL REFERENCES commits(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    status VARCHAR(50) NOT NULL, -- added, removed, modified, renamed, copied
    additions INTEGER NOT NULL DEFAULT 0,
    deletions INTEGER NOT NULL DEFAULT 0,
    changes INTEGER NOT NULL DEFAULT 0,
    patch TEXT,
    previous_filename TEXT,
    UNIQUE(commit_id, filename)
);

CREATE INDEX IF NOT EXISTS idx_commit_files_commit_id ON commit_files(commit_id);

-- ----------------------------------------------------------------------------
-- 7. PULL REQUESTS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pull_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    repository_id UUID NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    github_pr_id BIGINT NOT NULL,
    number INTEGER NOT NULL,
    title TEXT NOT NULL,
    body TEXT,
    state VARCHAR(50) NOT NULL, -- open, closed
    is_draft BOOLEAN NOT NULL DEFAULT FALSE,
    is_merged BOOLEAN NOT NULL DEFAULT FALSE,
    review_status VARCHAR(50) NOT NULL DEFAULT 'pending', -- pending, approved, changes_requested, commented
    author_username VARCHAR(255) NOT NULL,
    author_avatar_url TEXT,
    requested_reviewers JSONB NOT NULL DEFAULT '[]'::jsonb,
    source_branch VARCHAR(255) NOT NULL,
    target_branch VARCHAR(255) NOT NULL,
    additions INTEGER NOT NULL DEFAULT 0,
    deletions INTEGER NOT NULL DEFAULT 0,
    changed_files INTEGER NOT NULL DEFAULT 0,
    mergeable BOOLEAN,
    mergeable_state VARCHAR(50),
    html_url TEXT NOT NULL,
    github_created_at TIMESTAMPTZ NOT NULL,
    github_updated_at TIMESTAMPTZ NOT NULL,
    merged_at TIMESTAMPTZ,
    closed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(repository_id, number)
);

CREATE INDEX IF NOT EXISTS idx_prs_user_updated ON pull_requests(user_id, github_updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_prs_repo_state ON pull_requests(repository_id, state);

-- ----------------------------------------------------------------------------
-- 8. PULL REQUEST REVIEWS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pull_request_reviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    pull_request_id UUID NOT NULL REFERENCES pull_requests(id) ON DELETE CASCADE,
    github_review_id BIGINT NOT NULL,
    reviewer_username VARCHAR(255) NOT NULL,
    reviewer_avatar_url TEXT,
    state VARCHAR(50) NOT NULL, -- APPROVED, CHANGES_REQUESTED, COMMENTED, DISMISSED
    body TEXT,
    submitted_at TIMESTAMPTZ NOT NULL,
    UNIQUE(pull_request_id, github_review_id)
);

-- ----------------------------------------------------------------------------
-- 9. ISSUES
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS issues (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    repository_id UUID NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    github_issue_id BIGINT NOT NULL,
    number INTEGER NOT NULL,
    title TEXT NOT NULL,
    body TEXT,
    state VARCHAR(50) NOT NULL, -- open, closed
    author_username VARCHAR(255) NOT NULL,
    author_avatar_url TEXT,
    assignees JSONB NOT NULL DEFAULT '[]'::jsonb,
    labels JSONB NOT NULL DEFAULT '[]'::jsonb,
    comments_count INTEGER NOT NULL DEFAULT 0,
    html_url TEXT NOT NULL,
    github_created_at TIMESTAMPTZ NOT NULL,
    github_updated_at TIMESTAMPTZ NOT NULL,
    closed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(repository_id, number)
);

CREATE INDEX IF NOT EXISTS idx_issues_user_updated ON issues(user_id, github_updated_at DESC);

-- ----------------------------------------------------------------------------
-- 10. WORKFLOW RUNS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS workflow_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    repository_id UUID NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    github_run_id BIGINT NOT NULL,
    workflow_name VARCHAR(255) NOT NULL,
    run_number INTEGER NOT NULL,
    event VARCHAR(100) NOT NULL,
    branch VARCHAR(255),
    head_sha VARCHAR(64),
    status VARCHAR(50) NOT NULL, -- queued, in_progress, completed
    conclusion VARCHAR(50), -- success, failure, cancelled, skipped, timed_out, neutral
    actor_username VARCHAR(255),
    html_url TEXT NOT NULL,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    duration_seconds INTEGER,
    github_created_at TIMESTAMPTZ NOT NULL,
    github_updated_at TIMESTAMPTZ NOT NULL,
    UNIQUE(repository_id, github_run_id)
);

CREATE INDEX IF NOT EXISTS idx_workflow_runs_user_created ON workflow_runs(user_id, github_created_at DESC);

-- ----------------------------------------------------------------------------
-- 11. WORKFLOW JOBS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS workflow_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    workflow_run_id UUID NOT NULL REFERENCES workflow_runs(id) ON DELETE CASCADE,
    github_job_id BIGINT NOT NULL,
    name VARCHAR(255) NOT NULL,
    status VARCHAR(50) NOT NULL,
    conclusion VARCHAR(50),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    html_url TEXT,
    UNIQUE(workflow_run_id, github_job_id)
);

-- ----------------------------------------------------------------------------
-- 12. RELEASES
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS releases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    repository_id UUID NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    github_release_id BIGINT NOT NULL,
    tag_name VARCHAR(255) NOT NULL,
    name VARCHAR(255),
    body TEXT,
    is_prerelease BOOLEAN NOT NULL DEFAULT FALSE,
    is_draft BOOLEAN NOT NULL DEFAULT FALSE,
    author_username VARCHAR(255),
    html_url TEXT NOT NULL,
    published_at TIMESTAMPTZ,
    github_created_at TIMESTAMPTZ NOT NULL,
    UNIQUE(repository_id, github_release_id)
);

CREATE INDEX IF NOT EXISTS idx_releases_user_published ON releases(user_id, published_at DESC);

-- ----------------------------------------------------------------------------
-- 13. ACTIVITY EVENTS (Webhook + Sync verified events, deduplicated)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS activity_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    repository_id UUID REFERENCES repositories(id) ON DELETE CASCADE,
    delivery_id VARCHAR(255) UNIQUE, -- X-GitHub-Delivery for strict idempotency
    event_type VARCHAR(100) NOT NULL, -- push, pull_request, pull_request_review, issues, issue_comment, workflow_run, release, create, delete
    action VARCHAR(100),
    actor_username VARCHAR(255),
    actor_avatar_url TEXT,
    title TEXT NOT NULL,
    summary TEXT,
    html_url TEXT,
    payload_meta JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_verified_webhook BOOLEAN NOT NULL DEFAULT FALSE,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_activity_user_occurred ON activity_events(user_id, occurred_at DESC);

-- ----------------------------------------------------------------------------
-- 14. NOTIFICATIONS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    repository_id UUID REFERENCES repositories(id) ON DELETE CASCADE,
    notification_type VARCHAR(100) NOT NULL, -- failed_workflow, new_pr, review_requested, pr_merged, new_issue, new_release
    title TEXT NOT NULL,
    message TEXT,
    html_url TEXT,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    dedup_key VARCHAR(255) UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_notifications_user_read ON notifications(user_id, is_read, created_at DESC);

-- ----------------------------------------------------------------------------
-- 15. SYNC STATUS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sync_status (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    state VARCHAR(50) NOT NULL DEFAULT 'idle', -- idle, syncing, completed, failed
    phase VARCHAR(100), -- discovering_repos, syncing_commits, syncing_prs, syncing_issues, syncing_actions, syncing_releases
    repos_total INTEGER NOT NULL DEFAULT 0,
    repos_synced INTEGER NOT NULL DEFAULT 0,
    commits_synced INTEGER NOT NULL DEFAULT 0,
    historical_complete BOOLEAN NOT NULL DEFAULT FALSE,
    last_synced_at TIMESTAMPTZ,
    error_message TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- ROW LEVEL SECURITY (RLS)
-- ============================================================================
-- Note: Backend uses service_role (bypasses RLS) and enforces user_id scoping.
-- Frontend uses Supabase anon/authenticated key with RLS enabled so users
-- can never read other users' rows or access secret columns.

ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE github_installations ENABLE ROW LEVEL SECURITY;
ALTER TABLE repositories ENABLE ROW LEVEL SECURITY;
ALTER TABLE branches ENABLE ROW LEVEL SECURITY;
ALTER TABLE commits ENABLE ROW LEVEL SECURITY;
ALTER TABLE commit_files ENABLE ROW LEVEL SECURITY;
ALTER TABLE pull_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE pull_request_reviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE issues ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflow_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE workflow_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE releases ENABLE ROW LEVEL SECURITY;
ALTER TABLE activity_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE sync_status ENABLE ROW LEVEL SECURITY;

-- Restrict direct public/anon access to sensitive token tables
REVOKE ALL ON users FROM anon, authenticated;
REVOKE ALL ON github_installations FROM anon, authenticated;

-- Allow authenticated Supabase Realtime subscribers to receive their own events
CREATE POLICY "Users can view own activity_events"
    ON activity_events FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can view own notifications"
    ON notifications FOR SELECT
    USING (auth.uid() = user_id);

-- Enable Supabase Realtime for live dashboard updates
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_publication WHERE pubname = 'supabase_realtime') THEN
        ALTER PUBLICATION supabase_realtime ADD TABLE activity_events;
        ALTER PUBLICATION supabase_realtime ADD TABLE notifications;
        ALTER PUBLICATION supabase_realtime ADD TABLE sync_status;
    END IF;
END $$;
