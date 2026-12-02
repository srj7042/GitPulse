import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, GitBranch } from "lucide-react";
import { api } from "../lib/api";
import { formatRelativeTime } from "../lib/utils";
import { Badge, Card } from "../components/ui/Primitives";

type TabKey = "commits" | "branches" | "pull_requests" | "issues" | "workflow_runs" | "releases";

export function RepositoryDetailPage() {
  const { repoId } = useParams<{ repoId: string }>();
  const [detail, setDetail] = useState<any>(null);
  const [tab, setTab] = useState<TabKey>("commits");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!repoId) return;
    setLoading(true);
    api
      .getRepositoryDetail(repoId)
      .then(setDetail)
      .catch(() => setDetail(null))
      .finally(() => setLoading(false));
  }, [repoId]);

  if (loading) return <Card className="h-64 animate-pulse" children={null} />;
  if (!detail) return <Card className="p-6 text-xs text-[#EF4444]">Repository not found.</Card>;

  const repo = detail.repository;
  const tabs: Array<{ key: TabKey; label: string; count: number }> = [
    { key: "commits", label: "Commits", count: detail.commits.length },
    { key: "branches", label: "Branches", count: detail.branches.length },
    { key: "pull_requests", label: "Pull Requests", count: detail.pull_requests.length },
    { key: "issues", label: "Issues", count: detail.issues.length },
    { key: "workflow_runs", label: "Actions", count: detail.workflow_runs.length },
    { key: "releases", label: "Releases", count: detail.releases.length },
  ];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <Link to="/repositories" className="inline-flex items-center gap-1.5 text-xs text-[#A1A1AA] hover:text-[#FAFAFA]">
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Repositories
        </Link>
        <a
          href={repo.html_url}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1.5 text-xs text-[#8B5CF6] hover:underline"
        >
          Open on GitHub <ExternalLink className="h-3.5 w-3.5" />
        </a>
      </div>

      <Card className="p-5 space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-lg font-semibold text-[#FAFAFA]">{repo.full_name}</h1>
          <Badge variant="muted">{repo.visibility}</Badge>
          {repo.language && <Badge variant="accent">{repo.language}</Badge>}
        </div>
        {repo.description && <p className="text-xs text-[#A1A1AA]">{repo.description}</p>}
        <div className="flex flex-wrap gap-4 pt-1 text-xs text-[#A1A1AA]">
          <span>Default branch: {repo.default_branch}</span>
          <span>Stars: {repo.stargazers_count}</span>
          <span>Forks: {repo.forks_count}</span>
          <span>Open issues: {repo.open_issues_count}</span>
        </div>
      </Card>

      <div className="flex flex-wrap gap-1.5">
        {tabs.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`rounded-md border px-3 py-1.5 text-xs font-medium ${
              tab === t.key
                ? "border-[#8B5CF6] bg-[#8B5CF6]/15 text-[#FAFAFA]"
                : "border-[#27272A] bg-[#141417] text-[#A1A1AA] hover:text-[#FAFAFA]"
            }`}
          >
            {t.label} ({t.count})
          </button>
        ))}
      </div>

      <Card className="divide-y divide-[#27272A]">
        {tab === "commits" &&
          (detail.commits.length === 0 ? (
            <div className="p-6 text-center text-xs text-[#A1A1AA]">No commits synced.</div>
          ) : (
            detail.commits.map((c: any) => (
              <div key={c.id} className="flex items-center justify-between gap-4 p-3.5 text-xs">
                <div className="min-w-0">
                  <Link to={`/commits/${c.sha}?repo_id=${repo.id}`} className="font-medium text-[#FAFAFA] hover:text-[#8B5CF6]">
                    {c.message.split("\n")[0]}
                  </Link>
                  <div className="mt-0.5 text-[#A1A1AA]">
                    {c.author_github_username ? `@${c.author_github_username}` : c.author_name} ·{" "}
                    {formatRelativeTime(c.author_date)}
                  </div>
                </div>
                <code className="font-mono text-[11px] text-[#8B5CF6]">{c.sha.slice(0, 7)}</code>
              </div>
            ))
          ))}

        {tab === "branches" &&
          (detail.branches.length === 0 ? (
            <div className="p-6 text-center text-xs text-[#A1A1AA]">No branches synced.</div>
          ) : (
            detail.branches.map((b: any) => (
              <div key={b.id} className="flex items-center justify-between p-3.5 text-xs">
                <div className="flex items-center gap-2">
                  <GitBranch className="h-3.5 w-3.5 text-[#A1A1AA]" />
                  <span className="font-mono text-[#FAFAFA]">{b.name}</span>
                  {b.is_protected && <Badge variant="warning">Protected</Badge>}
                </div>
                <code className="font-mono text-[11px] text-[#A1A1AA]">{b.head_sha.slice(0, 7)}</code>
              </div>
            ))
          ))}

        {tab === "pull_requests" &&
          (detail.pull_requests.length === 0 ? (
            <div className="p-6 text-center text-xs text-[#A1A1AA]">No pull requests synced.</div>
          ) : (
            detail.pull_requests.map((p: any) => (
              <div key={p.id} className="flex items-center justify-between p-3.5 text-xs">
                <div>
                  <span className="font-medium text-[#FAFAFA]">
                    #{p.number} {p.title}
                  </span>
                  <div className="text-[#A1A1AA]">
                    @{p.author_username} · {p.source_branch} → {p.target_branch}
                  </div>
                </div>
                <Badge variant={p.is_merged ? "accent" : p.state === "open" ? "success" : "danger"}>
                  {p.is_merged ? "merged" : p.state}
                </Badge>
              </div>
            ))
          ))}

        {tab === "issues" &&
          (detail.issues.length === 0 ? (
            <div className="p-6 text-center text-xs text-[#A1A1AA]">No issues synced.</div>
          ) : (
            detail.issues.map((i: any) => (
              <div key={i.id} className="flex items-center justify-between p-3.5 text-xs">
                <div>
                  <span className="font-medium text-[#FAFAFA]">
                    #{i.number} {i.title}
                  </span>
                  <div className="text-[#A1A1AA]">
                    @{i.author_username} · {formatRelativeTime(i.github_updated_at)}
                  </div>
                </div>
                <Badge variant={i.state === "open" ? "success" : "muted"}>{i.state}</Badge>
              </div>
            ))
          ))}

        {tab === "workflow_runs" &&
          (detail.workflow_runs.length === 0 ? (
            <div className="p-6 text-center text-xs text-[#A1A1AA]">No workflow runs synced.</div>
          ) : (
            detail.workflow_runs.map((r: any) => (
              <div key={r.id} className="flex items-center justify-between p-3.5 text-xs">
                <div>
                  <span className="font-medium text-[#FAFAFA]">
                    {r.workflow_name} #{r.run_number}
                  </span>
                  <div className="text-[#A1A1AA]">
                    {r.branch || "default"} · {formatRelativeTime(r.github_created_at)}
                  </div>
                </div>
                <Badge variant={r.conclusion === "success" ? "success" : r.conclusion === "failure" ? "danger" : "muted"}>
                  {r.conclusion || r.status}
                </Badge>
              </div>
            ))
          ))}

        {tab === "releases" &&
          (detail.releases.length === 0 ? (
            <div className="p-6 text-center text-xs text-[#A1A1AA]">No releases published.</div>
          ) : (
            detail.releases.map((rel: any) => (
              <div key={rel.id} className="flex items-center justify-between p-3.5 text-xs">
                <div>
                  <span className="font-medium text-[#FAFAFA]">
                    {rel.tag_name} {rel.name ? `— ${rel.name}` : ""}
                  </span>
                  <div className="text-[#A1A1AA]">{formatRelativeTime(rel.published_at)}</div>
                </div>
                {rel.is_prerelease && <Badge variant="warning">Prerelease</Badge>}
              </div>
            ))
          ))}
      </Card>
    </div>
  );
}
