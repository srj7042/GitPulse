import React, { useEffect, useState } from "react";
import { CircleDot, ExternalLink } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { formatRelativeTime } from "../lib/utils";
import type { Issue } from "../types/github";
import { Badge, Card, EmptyState } from "../components/ui/Primitives";

const ISSUE_FILTERS = [
  { key: "all", label: "All" },
  { key: "open", label: "Open" },
  { key: "closed", label: "Closed" },
  { key: "assigned", label: "Assigned to me" },
  { key: "created_by_me", label: "Created by me" },
];

export function IssuesPage() {
  const { selectedRepoId, lastRealtimeTick } = useAuth();
  const [filterBy, setFilterBy] = useState("all");
  const [issues, setIssues] = useState<Issue[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const params = new URLSearchParams();
    params.set("filter_by", filterBy);
    if (selectedRepoId) params.set("repo_id", selectedRepoId);
    setLoading(true);
    api
      .getIssues(params)
      .then(setIssues)
      .catch(() => setIssues([]))
      .finally(() => setLoading(false));
  }, [filterBy, selectedRepoId, lastRealtimeTick]);

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-lg font-semibold text-[#FAFAFA]">Issues</h1>
        <p className="text-xs text-[#A1A1AA]">
          Track open, closed, and assigned issues across all accessible repositories
        </p>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {ISSUE_FILTERS.map((f) => (
          <button
            key={f.key}
            onClick={() => setFilterBy(f.key)}
            className={`rounded-md border px-3 py-1.5 text-xs font-medium transition-colors ${
              filterBy === f.key
                ? "border-[#8B5CF6] bg-[#8B5CF6]/15 text-[#FAFAFA]"
                : "border-[#27272A] bg-[#141417] text-[#A1A1AA] hover:text-[#FAFAFA]"
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      {loading ? (
        <Card className="h-56 animate-pulse" children={null} />
      ) : issues.length === 0 ? (
        <EmptyState
          icon={CircleDot}
          title="No issues found"
          description="No issues match this filter across your accessible repositories."
        />
      ) : (
        <Card className="divide-y divide-[#27272A]">
          {issues.map((issue) => (
            <div key={issue.id} className="flex flex-col gap-2 p-4 lg:flex-row lg:items-center lg:justify-between">
              <div className="min-w-0 space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant={issue.state === "open" ? "success" : "muted"}>
                    {issue.state}
                  </Badge>
                  <span className="text-sm font-medium text-[#FAFAFA]">
                    #{issue.number} {issue.title}
                  </span>
                  {issue.labels.map((lb) => (
                    <Badge key={lb.name} variant="default">
                      {lb.name}
                    </Badge>
                  ))}
                </div>
                <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-[#A1A1AA]">
                  <span className="font-medium text-[#FAFAFA]">{issue.repository_full_name}</span>
                  <span>opened by @{issue.author_username}</span>
                  {issue.assignees.length > 0 && (
                    <span>assignees: {issue.assignees.map((a) => `@${a}`).join(", ")}</span>
                  )}
                  <span>{issue.comments_count} comments</span>
                  <span>updated {formatRelativeTime(issue.github_updated_at)}</span>
                </div>
              </div>
              <a
                href={issue.html_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex shrink-0 items-center gap-1 rounded border border-[#27272A] bg-[#09090B] px-2.5 py-1 text-xs text-[#FAFAFA] hover:border-[#8B5CF6]"
              >
                View Issue <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          ))}
        </Card>
      )}
    </div>
  );
}
