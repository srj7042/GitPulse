import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  GitBranch,
  GitCommitHorizontal,
  Search,
  ShieldAlert,
} from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { formatDateTime } from "../lib/utils";
import type { PaginatedCommits } from "../types/github";
import { Badge, Button, Card, EmptyState } from "../components/ui/Primitives";

export function CommitsPage() {
  const { selectedRepoId, dateFilter, lastRealtimeTick } = useAuth();
  const [data, setData] = useState<PaginatedCommits | null>(null);
  const [loading, setLoading] = useState(true);

  const [q, setQ] = useState("");
  const [author, setAuthor] = useState("");
  const [branch, setBranch] = useState("");
  const [sort, setSort] = useState<"newest" | "oldest">("newest");
  const [page, setPage] = useState(1);

  useEffect(() => {
    setPage(1);
  }, [selectedRepoId, dateFilter, q, author, branch, sort]);

  useEffect(() => {
    const params = new URLSearchParams();
    if (selectedRepoId) params.set("repo_id", selectedRepoId);
    if (q.trim()) params.set("q", q.trim());
    if (author.trim()) params.set("author", author.trim());
    if (branch.trim()) params.set("branch", branch.trim());
    params.set("sort", sort);
    params.set("page", String(page));
    params.set("page_size", "25");
    params.set("date_preset", dateFilter.preset);
    if (dateFilter.preset === "custom") {
      if (dateFilter.startDate) params.set("start_date", new Date(dateFilter.startDate).toISOString());
      if (dateFilter.endDate) params.set("end_date", new Date(dateFilter.endDate).toISOString());
    }

    setLoading(true);
    api
      .getCommits(params)
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, [selectedRepoId, dateFilter, q, author, branch, sort, page, lastRealtimeTick]);

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-lg font-semibold text-[#FAFAFA]">Live Commit Explorer</h1>
        <p className="text-xs text-[#A1A1AA]">
          Full commit history across all accessible repositories with Git author vs. GitHub pusher clarity
        </p>
      </div>

      {/* Filters */}
      <Card className="p-3">
        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#A1A1AA]" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search commit message or SHA..."
              className="h-8 w-full rounded-md border border-[#27272A] bg-[#09090B] pl-8 pr-2.5 text-xs text-[#FAFAFA] placeholder-[#A1A1AA] focus:border-[#8B5CF6] focus:outline-none"
            />
          </div>
          <input
            type="text"
            value={author}
            onChange={(e) => setAuthor(e.target.value)}
            placeholder="Filter by author / username..."
            className="h-8 w-full rounded-md border border-[#27272A] bg-[#09090B] px-2.5 text-xs text-[#FAFAFA] placeholder-[#A1A1AA] focus:border-[#8B5CF6] focus:outline-none"
          />
          <input
            type="text"
            value={branch}
            onChange={(e) => setBranch(e.target.value)}
            placeholder="Filter by branch..."
            className="h-8 w-full rounded-md border border-[#27272A] bg-[#09090B] px-2.5 text-xs text-[#FAFAFA] placeholder-[#A1A1AA] focus:border-[#8B5CF6] focus:outline-none"
          />
          <select
            value={sort}
            onChange={(e) => setSort(e.target.value as "newest" | "oldest")}
            className="h-8 w-full rounded-md border border-[#27272A] bg-[#09090B] px-2.5 text-xs text-[#FAFAFA] focus:border-[#8B5CF6] focus:outline-none"
          >
            <option value="newest">Sort: Newest first</option>
            <option value="oldest">Sort: Oldest first</option>
          </select>
        </div>
      </Card>

      {loading ? (
        <Card className="h-64 animate-pulse" children={null} />
      ) : !data || data.items.length === 0 ? (
        <EmptyState
          icon={GitCommitHorizontal}
          title="No commits found"
          description="No synchronized commits match your current filters."
        />
      ) : (
        <Card className="overflow-hidden">
          <div className="divide-y divide-[#27272A]">
            {data.items.map((c) => {
              const title = c.message.split("\n")[0];
              return (
                <div key={c.id} className="flex flex-col gap-2 p-4 hover:bg-[#1C1C21]/40 lg:flex-row lg:items-center lg:justify-between">
                  <div className="min-w-0 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <Link
                        to={`/commits/${c.sha}?repo_id=${c.repository_id}`}
                        className="text-sm font-medium text-[#FAFAFA] hover:text-[#8B5CF6] truncate"
                      >
                        {title}
                      </Link>
                      {c.verification_verified ? (
                        <Badge variant="success">
                          <CheckCircle2 className="h-3 w-3" />
                          Verified
                        </Badge>
                      ) : (
                        <Badge variant="muted">
                          <ShieldAlert className="h-3 w-3" />
                          Unverified
                        </Badge>
                      )}
                      {c.associated_pr_number && (
                        <Badge variant="accent">PR #{c.associated_pr_number}</Badge>
                      )}
                    </div>

                    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-[#A1A1AA]">
                      <span className="font-medium text-[#FAFAFA]">{c.repository_full_name}</span>
                      {c.branch && (
                        <span className="inline-flex items-center gap-1">
                          <GitBranch className="h-3 w-3" />
                          {c.branch}
                        </span>
                      )}
                      <span>
                        Git Author: <strong className="font-medium text-[#FAFAFA]">{c.author_name}</strong>
                        {c.author_github_username ? ` (@${c.author_github_username})` : ""}
                      </span>
                      <span>
                        Committer: <strong className="font-medium text-[#FAFAFA]">{c.committer_name}</strong>
                        {c.committer_github_username ? ` (@${c.committer_github_username})` : ""}
                      </span>
                    </div>

                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-[#A1A1AA]">
                      <span>Authored: {formatDateTime(c.author_date)}</span>
                      <span>Committed: {formatDateTime(c.committer_date)}</span>
                      {c.pushed_at && <span>Pushed: {formatDateTime(c.pushed_at)}</span>}
                    </div>
                  </div>

                  <div className="flex shrink-0 items-center gap-3 text-xs">
                    <div className="text-right font-mono">
                      <span className="text-[#A1A1AA] mr-2">{c.files_changed} files</span>
                      <span className="text-[#22C55E] mr-1.5">+{c.additions}</span>
                      <span className="text-[#EF4444]">-{c.deletions}</span>
                    </div>
                    <Link
                      to={`/commits/${c.sha}?repo_id=${c.repository_id}`}
                      className="rounded border border-[#27272A] bg-[#09090B] px-2 py-1 font-mono text-[11px] text-[#8B5CF6] hover:border-[#8B5CF6]"
                    >
                      {c.sha.slice(0, 7)}
                    </Link>
                    <a
                      href={c.html_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-[#A1A1AA] hover:text-[#FAFAFA]"
                      title="Open on GitHub"
                    >
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="flex items-center justify-between border-t border-[#27272A] px-4 py-3 text-xs text-[#A1A1AA]">
            <span>
              Showing page {data.page} of {data.total_pages} ({data.total} commits)
            </span>
            <div className="flex items-center gap-2">
              <Button
                size="sm"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                <ChevronLeft className="h-3.5 w-3.5" />
                Prev
              </Button>
              <Button
                size="sm"
                disabled={page >= data.total_pages}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
                <ChevronRight className="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
