import React, { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { ArrowLeft, CheckCircle2, ExternalLink, FileCode2, GitBranch } from "lucide-react";
import { api } from "../lib/api";
import { formatDateTime } from "../lib/utils";
import type { CommitDetail } from "../types/github";
import { Badge, Card, DiffViewer } from "../components/ui/Primitives";

export function CommitDetailPage() {
  const { sha } = useParams<{ sha: string }>();
  const [searchParams] = useSearchParams();
  const repoId = searchParams.get("repo_id") || undefined;
  const [commit, setCommit] = useState<CommitDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!sha) return;
    setLoading(true);
    api
      .getCommitDetail(sha, repoId)
      .then(setCommit)
      .catch((err) => setError(err?.message || "Commit not found"))
      .finally(() => setLoading(false));
  }, [sha, repoId]);

  if (loading) {
    return <Card className="h-64 animate-pulse" children={null} />;
  }

  if (error || !commit) {
    return (
      <Card className="p-6 text-xs text-[#EF4444]">
        {error || "Commit not found"}
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <Link to="/commits" className="inline-flex items-center gap-1.5 text-xs text-[#A1A1AA] hover:text-[#FAFAFA]">
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Commit Explorer
        </Link>
        <a
          href={commit.html_url}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1.5 text-xs text-[#8B5CF6] hover:underline"
        >
          View on GitHub <ExternalLink className="h-3.5 w-3.5" />
        </a>
      </div>

      <Card className="p-5 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <h1 className="text-base font-semibold text-[#FAFAFA] whitespace-pre-wrap">{commit.message}</h1>
            <div className="flex flex-wrap items-center gap-2 text-xs text-[#A1A1AA]">
              <span className="font-medium text-[#FAFAFA]">{commit.repository_full_name}</span>
              {commit.branch && (
                <Badge variant="default">
                  <GitBranch className="h-3 w-3" />
                  {commit.branch}
                </Badge>
              )}
              {commit.verification_verified && (
                <Badge variant="success">
                  <CheckCircle2 className="h-3 w-3" />
                  Verified ({commit.verification_reason || "valid"})
                </Badge>
              )}
              {commit.associated_pr_number && (
                <Badge variant="accent">PR #{commit.associated_pr_number}</Badge>
              )}
            </div>
          </div>
          <code className="rounded border border-[#27272A] bg-[#09090B] px-2.5 py-1 font-mono text-xs text-[#FAFAFA]">
            {commit.sha}
          </code>
        </div>

        <div className="grid grid-cols-1 gap-3 border-t border-[#27272A] pt-4 text-xs sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <span className="block text-[#A1A1AA]">Git Author</span>
            <span className="font-medium text-[#FAFAFA]">
              {commit.author_name} {commit.author_github_username ? `(@${commit.author_github_username})` : ""}
            </span>
            <span className="block text-[11px] text-[#A1A1AA]">{formatDateTime(commit.author_date)}</span>
          </div>
          <div>
            <span className="block text-[#A1A1AA]">Committer / GitHub Account</span>
            <span className="font-medium text-[#FAFAFA]">
              {commit.committer_name} {commit.committer_github_username ? `(@${commit.committer_github_username})` : ""}
            </span>
            <span className="block text-[11px] text-[#A1A1AA]">{formatDateTime(commit.committer_date)}</span>
          </div>
          <div>
            <span className="block text-[#A1A1AA]">Push Event Timestamp</span>
            <span className="font-medium text-[#FAFAFA]">{formatDateTime(commit.pushed_at)}</span>
          </div>
          <div>
            <span className="block text-[#A1A1AA]">Parent Commits</span>
            <div className="flex flex-wrap gap-1.5 mt-0.5">
              {commit.parent_shas.length === 0 ? (
                <span className="text-[#A1A1AA]">Root commit</span>
              ) : (
                commit.parent_shas.map((p) => (
                  <Link
                    key={p}
                    to={`/commits/${p}?repo_id=${commit.repository_id}`}
                    className="font-mono text-[11px] text-[#8B5CF6] hover:underline"
                  >
                    {p.slice(0, 7)}
                  </Link>
                ))
              )}
            </div>
          </div>
        </div>
      </Card>

      <div className="flex items-center justify-between text-xs text-[#A1A1AA]">
        <span>{commit.files_changed} changed file(s)</span>
        <div className="font-mono">
          <span className="text-[#22C55E] mr-2">+{commit.additions} additions</span>
          <span className="text-[#EF4444]">-{commit.deletions} deletions</span>
        </div>
      </div>

      <div className="space-y-3">
        {commit.files.map((file) => (
          <Card key={file.filename} className="overflow-hidden">
            <div className="flex items-center justify-between border-b border-[#27272A] bg-[#101012] px-4 py-2 text-xs">
              <div className="flex items-center gap-2 font-mono text-[#FAFAFA]">
                <FileCode2 className="h-3.5 w-3.5 text-[#A1A1AA]" />
                <span>{file.filename}</span>
                <Badge variant="muted">{file.status}</Badge>
              </div>
              <div className="font-mono text-[11px]">
                <span className="text-[#22C55E] mr-2">+{file.additions}</span>
                <span className="text-[#EF4444]">-{file.deletions}</span>
              </div>
            </div>
            <DiffViewer patch={file.patch} />
          </Card>
        ))}
      </div>
    </div>
  );
}
