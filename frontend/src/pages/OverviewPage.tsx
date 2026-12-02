import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  ExternalLink,
  FolderGit2,
  GitCommitHorizontal,
  GitMerge,
  GitPullRequest,
  PlayCircle,
  RefreshCw,
} from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { formatRelativeTime } from "../lib/utils";
import type { OverviewMetrics } from "../types/github";
import { Badge, Button, Card, EmptyState } from "../components/ui/Primitives";

export function OverviewPage() {
  const { selectedRepoId, dateFilter, syncStatus, triggerSync, lastRealtimeTick } = useAuth();
  const [metrics, setMetrics] = useState<OverviewMetrics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const params = new URLSearchParams();
    if (selectedRepoId) params.set("repo_id", selectedRepoId);
    params.set("date_preset", dateFilter.preset);
    if (dateFilter.preset === "custom") {
      if (dateFilter.startDate) params.set("start_date", new Date(dateFilter.startDate).toISOString());
      if (dateFilter.endDate) params.set("end_date", new Date(dateFilter.endDate).toISOString());
    }
    setLoading(true);
    api
      .getOverview(params)
      .then(setMetrics)
      .catch(() => setMetrics(null))
      .finally(() => setLoading(false));
  }, [selectedRepoId, dateFilter, syncStatus?.state, lastRealtimeTick]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-[#FAFAFA]">Overview</h1>
          <p className="text-xs text-[#A1A1AA]">
            Real-time metrics synchronized from your connected GitHub installations
          </p>
        </div>
        {syncStatus && (
          <div className="flex items-center gap-2 text-xs text-[#A1A1AA]">
            {syncStatus.state === "syncing" && (
              <Badge variant="accent">
                <RefreshCw className="h-3 w-3 animate-spin" />
                {syncStatus.phase || "Synchronizing..."} ({syncStatus.repos_synced}/{syncStatus.repos_total})
              </Badge>
            )}
            {syncStatus.state === "failed" && (
              <Badge variant="danger">
                Sync failed: {syncStatus.error_message || "Unknown error"}
              </Badge>
            )}
            {syncStatus.last_synced_at && (
              <span>Last synced {formatRelativeTime(syncStatus.last_synced_at)}</span>
            )}
          </div>
        )}
      </div>

      {syncStatus && !syncStatus.historical_complete && syncStatus.state !== "idle" && (
        <div className="rounded-lg border border-[#F59E0B]/30 bg-[#F59E0B]/10 px-4 py-2.5 text-xs text-[#F59E0B]">
          Historical synchronization is in progress or incomplete. Displayed metrics reflect currently synchronized data.
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <Card key={i} className="h-24 animate-pulse bg-[#141417]" children={null} />
          ))}
        </div>
      ) : !metrics || !metrics.has_data ? (
        <EmptyState
          icon={FolderGit2}
          title="No synchronized GitHub data yet"
          description="Install the GitPulse GitHub App on your personal or organization repositories, or trigger a synchronization to populate your command center."
          action={
            <Button variant="primary" onClick={() => triggerSync(false)}>
              <RefreshCw className="h-3.5 w-3.5" />
              Start Initial Sync
            </Button>
          }
        />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <MetricCard label="Accessible Repositories" value={metrics.total_repositories} icon={FolderGit2} />
            <MetricCard label="Total Commits" value={metrics.total_commits} icon={GitCommitHorizontal} />
            <MetricCard label="Commits This Week" value={metrics.commits_this_week} icon={GitCommitHorizontal} />
            <MetricCard label="Commits This Month" value={metrics.commits_this_month} icon={GitCommitHorizontal} />
            <MetricCard label="Total Pull Requests" value={metrics.total_pull_requests} icon={GitPullRequest} />
            <MetricCard label="Open Pull Requests" value={metrics.open_pull_requests} icon={GitPullRequest} />
            <MetricCard label="Merged Pull Requests" value={metrics.merged_pull_requests} icon={GitMerge} />
            <MetricCard
              label="Actions Success Rate"
              value={metrics.actions_success_rate !== null ? `${metrics.actions_success_rate}%` : "No runs"}
              icon={PlayCircle}
              sublabel={`${metrics.open_issues} open issues`}
            />
          </div>

          <Card className="p-4">
            <div className="mb-3 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <AlertCircle className="h-4 w-4 text-[#EF4444]" />
                <h2 className="text-sm font-medium text-[#FAFAFA]">Recent Workflow Failures</h2>
              </div>
              <Link to="/actions" className="text-xs text-[#8B5CF6] hover:underline">
                View all runs
              </Link>
            </div>
            {metrics.recent_workflow_failures.length === 0 ? (
              <p className="py-4 text-center text-xs text-[#A1A1AA]">
                No recent workflow failures recorded.
              </p>
            ) : (
              <div className="divide-y divide-[#27272A]">
                {metrics.recent_workflow_failures.map((run) => (
                  <div key={run.id} className="flex items-center justify-between gap-4 py-2.5 text-xs">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <Badge variant="danger">Failed</Badge>
                        <span className="font-medium text-[#FAFAFA] truncate">
                          {run.workflow_name} #{run.run_number}
                        </span>
                      </div>
                      <div className="mt-1 text-[#A1A1AA]">
                        {run.repository_full_name} · branch <code>{run.branch || "default"}</code> ·{" "}
                        {formatRelativeTime(run.github_created_at)}
                      </div>
                    </div>
                    <a
                      href={run.html_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex shrink-0 items-center gap-1 text-[#A1A1AA] hover:text-[#FAFAFA]"
                    >
                      Logs <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </>
      )}
    </div>
  );
}

function MetricCard({
  label,
  value,
  icon: Icon,
  sublabel,
}: {
  label: string;
  value: string | number;
  icon: React.ComponentType<{ className?: string }>;
  sublabel?: string;
}) {
  return (
    <Card className="p-4">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-[#A1A1AA]">{label}</span>
        <Icon className="h-4 w-4 text-[#A1A1AA]" />
      </div>
      <div className="mt-2 text-2xl font-semibold tracking-tight text-[#FAFAFA]">{value}</div>
      {sublabel && <div className="mt-1 text-[11px] text-[#A1A1AA]">{sublabel}</div>}
    </Card>
  );
}
