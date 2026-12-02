import type {
  ActivityEvent,
  AnalyticsData,
  AuthMeResponse,
  CommitDetail,
  Issue,
  NotificationItem,
  OverviewMetrics,
  PaginatedCommits,
  PullRequest,
  Release,
  Repository,
  SyncStatus,
  WorkflowRun,
} from "../types/github";

const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) detail = err.detail;
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getMe: () => request<AuthMeResponse>("/api/auth/me"),
  getGitHubLoginUrl: () => request<{ url: string }>("/api/auth/github/login"),
  getGitHubInstallUrl: () => request<{ url: string }>("/api/auth/github/install"),
  getGitHubManifest: () =>
    request<{ action_url: string; manifest: string }>("/api/auth/github/manifest"),
  configureGitHubApp: (payload: {
    app_id: string;
    app_slug: string;
    client_id: string;
    client_secret: string;
    private_key: string;
    webhook_secret?: string;
  }) =>
    request<{ status: string; github_configured: boolean }>("/api/auth/github/configure", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  disconnectGitHub: () => request<{ status: string }>("/api/auth/disconnect", { method: "POST" }),
  logout: () => request<{ status: string }>("/api/auth/logout", { method: "POST" }),

  getOverview: (params: URLSearchParams) =>
    request<OverviewMetrics>(`/api/dashboard/overview?${params.toString()}`),

  getCommits: (params: URLSearchParams) =>
    request<PaginatedCommits>(`/api/commits?${params.toString()}`),
  getCommitDetail: (sha: string, repoId?: string) =>
    request<CommitDetail>(`/api/commits/${encodeURIComponent(sha)}${repoId ? `?repo_id=${encodeURIComponent(repoId)}` : ""}`),

  getPullRequests: (params: URLSearchParams) =>
    request<PullRequest[]>(`/api/pull-requests?${params.toString()}`),

  getWorkflowRuns: (params: URLSearchParams) =>
    request<WorkflowRun[]>(`/api/actions/runs?${params.toString()}`),
  rerunWorkflow: (runId: string) =>
    request<{ status: string }>(`/api/actions/runs/${encodeURIComponent(runId)}/rerun`, { method: "POST" }),

  getRepositories: () => request<Repository[]>("/api/repositories"),
  getRepositoryDetail: (repoId: string) => request<any>(`/api/repositories/${encodeURIComponent(repoId)}`),

  getIssues: (params: URLSearchParams) =>
    request<Issue[]>(`/api/issues?${params.toString()}`),

  getReleases: (params: URLSearchParams) =>
    request<Release[]>(`/api/releases?${params.toString()}`),

  getAnalytics: (params: URLSearchParams) =>
    request<AnalyticsData>(`/api/analytics?${params.toString()}`),

  getActivity: (params: URLSearchParams) =>
    request<ActivityEvent[]>(`/api/activity?${params.toString()}`),

  globalSearch: (q: string) =>
    request<any>(`/api/search?q=${encodeURIComponent(q)}`),

  getNotifications: () => request<NotificationItem[]>("/api/notifications"),
  markNotificationRead: (id: string) =>
    request<{ status: string }>(`/api/notifications/${encodeURIComponent(id)}/read`, { method: "POST" }),
  markAllNotificationsRead: () =>
    request<{ status: string }>("/api/notifications/read-all", { method: "POST" }),

  getSyncStatus: () => request<SyncStatus>("/api/sync/status"),
  triggerSync: (incremental = true) =>
    request<{ status: string }>(`/api/sync/trigger?incremental=${incremental}`, { method: "POST" }),
  retrySync: () => request<{ status: string }>("/api/sync/retry", { method: "POST" }),
};
