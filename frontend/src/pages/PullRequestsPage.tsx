import React, { useEffect, useState } from "react";
import { ExternalLink, GitMerge, GitPullRequest } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { formatRelativeTime } from "../lib/utils";
import type { PullRequest } from "../types/github";
import { Badge, Card, EmptyState } from "../components/ui/Primitives";

const PR_FILTERS = [
  { key: "all", label: "All" },
  { key: "open", label: "Open" },
  { key: "merged", label: "Merged" },
  { key: "closed", label: "Closed" },
  { key: "draft", label: "Draft" },
  { key: "awaiting_review", label: "Awaiting review" },
  { key: "created_by_me", label: "Created by me" },
];

export function PullRequestsPage() {
  const { selectedRepoId, lastRealtimeTick } = useAuth();
  const [filterBy, setFilterBy] = useState("all");
  const [prs, setPrs] = useState<PullRequest[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const params = new URLSearchParams();
    params.set("filter_by", filterBy);
    if (selectedRepoId) params.set("repo_id", selectedRepoId);
    setLoading(true);
    api
      .getPullRequests(params)
      .then(setPrs)
      .catch(() => setPrs([]))
      .finally(() => setLoading(false));
  }, [filterBy, selectedRepoId, lastRealtimeTick]);

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-lg font-semibold text-[#FAFAFA]">Pull Request Center</h1>
        <p className="text-xs text-[#A1A1AA]">
          Track pull requests, review statuses, mergeability, and diff stats across repositories
        </p>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {PR_FILTERS.map((f) => (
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
      ) : prs.length === 0 ? (
        <EmptyState
          icon={GitPullRequest}
          title="No pull requests found"
          description="No pull requests match this filter across your accessible repositories."
        />
      ) : (
        <Card className="divide-y divide-[#27272A]">
          {prs.map((pr) => (
            <div key={pr.id} className="flex flex-col gap-2.5 p-4 lg:flex-row lg:items-center lg:justify-between">
              <div className="min-w-0 space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  {pr.is_merged ? (
                    <Badge variant="accent">
                      <GitMerge className="h-3 w-3" />
                      Merged
                    </Badge>
                  ) : pr.state === "open" ? (
                    <Badge variant="success">Open</Badge>
                  ) : (
                    <Badge variant="danger">Closed</Badge>
                  )}
                  {pr.is_draft && <Badge variant="muted">Draft</Badge>}
                  <span className="text-sm font-medium text-[#FAFAFA]">
                    #{pr.number} {pr.title}
                  </span>
                </div>

                <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-[#A1A1AA]">
                  <span className="font-medium text-[#FAFAFA]">{pr.repository_full_name}</span>
                  <span>by @{pr.author_username}</span>
                  <span className="font-mono text-[11px]">
                    {pr.source_branch} → {pr.target_branch}
                  </span>
                  <Badge
                    variant={
                      pr.review_status === "approved"
                        ? "success"
                        : pr.review_status === "changes_requested"
                        ? "danger"
                        : "muted"
                    }
                  >
                    Review: {pr.review_status.replace("_", " ")}
                  </Badge>
                  {pr.mergeable !== null && pr.mergeable !== undefined && (
                    <span>{pr.mergeable ? "Mergeable" : "Conflicts"}</span>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-x-4 text-[11px] text-[#A1A1AA]">
                  <span>Created {formatRelativeTime(pr.github_created_at)}</span>
                  <span>Updated {formatRelativeTime(pr.github_updated_at)}</span>
                  {pr.merged_at && <span>Merged {formatRelativeTime(pr.merged_at)}</span>}
                  {pr.requested_reviewers.length > 0 && (
                    <span>Reviewers: {pr.requested_reviewers.map((r) => `@${r}`).join(", ")}</span>
                  )}
                </div>
              </div>

              <div className="flex shrink-0 items-center gap-3 text-xs">
                <div className="font-mono">
                  <span className="text-[#A1A1AA] mr-2">{pr.changed_files} files</span>
                  <span className="text-[#22C55E] mr-1.5">+{pr.additions}</span>
                  <span className="text-[#EF4444]">-{pr.deletions}</span>
                </div>
                <a
                  href={pr.html_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 rounded border border-[#27272A] bg-[#09090B] px-2.5 py-1 text-xs text-[#FAFAFA] hover:border-[#8B5CF6]"
                >
                  Open PR <ExternalLink className="h-3 w-3" />
                </a>
              </div>
            </div>
          ))}
        </Card>
      )}
    </div>
  );
}
