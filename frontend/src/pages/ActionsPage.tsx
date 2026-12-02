import React, { useEffect, useState } from "react";
import {
  CheckCircle2,
  Clock,
  ExternalLink,
  PlayCircle,
  RotateCw,
  XCircle,
} from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { formatDateTime, formatDuration } from "../lib/utils";
import type { WorkflowRun } from "../types/github";
import { Badge, Button, Card, EmptyState } from "../components/ui/Primitives";

export function ActionsPage() {
  const { selectedRepoId, lastRealtimeTick } = useAuth();
  const [runs, setRuns] = useState<WorkflowRun[]>([]);
  const [statusFilter, setStatusFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [expandedRun, setExpandedRun] = useState<string | null>(null);
  const [rerunningId, setRerunningId] = useState<string | null>(null);

  const loadRuns = () => {
    const params = new URLSearchParams();
    if (selectedRepoId) params.set("repo_id", selectedRepoId);
    if (statusFilter !== "all") params.set("status_filter", statusFilter);
    setLoading(true);
    api
      .getWorkflowRuns(params)
      .then(setRuns)
      .catch(() => setRuns([]))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadRuns();
  }, [selectedRepoId, statusFilter, lastRealtimeTick]);

  const handleRerun = async (runId: string) => {
    setRerunningId(runId);
    try {
      await api.rerunWorkflow(runId);
      loadRuns();
    } catch {
      // ignore
    } finally {
      setRerunningId(null);
    }
  };

  const renderStatusBadge = (run: WorkflowRun) => {
    if (run.conclusion === "success") {
      return (
        <Badge variant="success">
          <CheckCircle2 className="h-3 w-3" />
          Success
        </Badge>
      );
    }
    if (run.conclusion === "failure") {
      return (
        <Badge variant="danger">
          <XCircle className="h-3 w-3" />
          Failure
        </Badge>
      );
    }
    if (run.conclusion === "cancelled") {
      return <Badge variant="muted">Cancelled</Badge>;
    }
    if (run.status === "in_progress") {
      return <Badge variant="warning">Running</Badge>;
    }
    return (
      <Badge variant="muted">
        <Clock className="h-3 w-3" />
        Queued
      </Badge>
    );
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-lg font-semibold text-[#FAFAFA]">GitHub Actions Monitor</h1>
          <p className="text-xs text-[#A1A1AA]">
            Workflow runs, job statuses, execution durations, and failure re-runs
          </p>
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="h-8 rounded-md border border-[#27272A] bg-[#141417] px-2.5 text-xs text-[#FAFAFA]"
        >
          <option value="all">All statuses</option>
          <option value="success">Success</option>
          <option value="failure">Failure</option>
          <option value="running">Running</option>
          <option value="queued">Queued</option>
          <option value="cancelled">Cancelled</option>
        </select>
      </div>

      {loading ? (
        <Card className="h-56 animate-pulse" children={null} />
      ) : runs.length === 0 ? (
        <EmptyState
          icon={PlayCircle}
          title="No workflow runs found"
          description="No GitHub Actions workflow runs match your current filters."
        />
      ) : (
        <Card className="divide-y divide-[#27272A]">
          {runs.map((run) => (
            <div key={run.id} className="p-4 space-y-2.5">
              <div className="flex flex-col gap-2 lg:flex-row lg:items-center lg:justify-between">
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    {renderStatusBadge(run)}
                    <button
                      onClick={() => setExpandedRun(expandedRun === run.id ? null : run.id)}
                      className="text-sm font-medium text-[#FAFAFA] hover:text-[#8B5CF6] text-left"
                    >
                      {run.workflow_name} #{run.run_number}
                    </button>
                    <Badge variant="muted">{run.event}</Badge>
                  </div>
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-[#A1A1AA]">
                    <span className="font-medium text-[#FAFAFA]">{run.repository_full_name}</span>
                    {run.branch && <span>branch: {run.branch}</span>}
                    <span>Duration: {formatDuration(run.duration_seconds)}</span>
                    <span>Started: {formatDateTime(run.started_at || run.github_created_at)}</span>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-2">
                  {run.conclusion === "failure" && (
                    <Button
                      size="sm"
                      variant="secondary"
                      disabled={rerunningId === run.id}
                      onClick={() => handleRerun(run.id)}
                    >
                      <RotateCw className={`h-3 w-3 ${rerunningId === run.id ? "animate-spin" : ""}`} />
                      Re-run failed
                    </Button>
                  )}
                  <a
                    href={run.html_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 rounded border border-[#27272A] bg-[#09090B] px-2.5 py-1.5 text-xs text-[#FAFAFA] hover:border-[#8B5CF6]"
                  >
                    Open Logs <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
              </div>

              {expandedRun === run.id && (
                <div className="rounded-md border border-[#27272A] bg-[#09090B] p-3">
                  <div className="mb-2 text-[11px] font-medium uppercase tracking-wider text-[#A1A1AA]">
                    Jobs ({run.jobs.length})
                  </div>
                  {run.jobs.length === 0 ? (
                    <p className="text-xs text-[#A1A1AA]">No job metadata synced for this run.</p>
                  ) : (
                    <div className="space-y-1.5">
                      {run.jobs.map((job) => (
                        <div key={job.id} className="flex items-center justify-between text-xs">
                          <span className="text-[#FAFAFA]">{job.name}</span>
                          <Badge
                            variant={
                              job.conclusion === "success"
                                ? "success"
                                : job.conclusion === "failure"
                                ? "danger"
                                : "muted"
                            }
                          >
                            {job.conclusion || job.status}
                          </Badge>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
        </Card>
      )}
    </div>
  );
}
