import React from "react";
import { Link } from "react-router-dom";
import { ExternalLink, FolderGit2, GitBranch, GitFork, Lock, Star } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { formatRelativeTime } from "../lib/utils";
import { Badge, Card, EmptyState } from "../components/ui/Primitives";

export function RepositoriesPage() {
  const { repositories } = useAuth();

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-lg font-semibold text-[#FAFAFA]">Repository Explorer</h1>
        <p className="text-xs text-[#A1A1AA]">
          Automatically discovered repositories from your connected GitHub App installations
        </p>
      </div>

      {repositories.length === 0 ? (
        <EmptyState
          icon={FolderGit2}
          title="No repositories discovered"
          description="Grant the GitPulse GitHub App access to one or more repositories and run a sync."
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {repositories.map((repo) => (
            <Card key={repo.id} className="flex flex-col justify-between p-4 space-y-3">
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <Link
                    to={`/repositories/${repo.id}`}
                    className="text-sm font-semibold text-[#FAFAFA] hover:text-[#8B5CF6] truncate"
                  >
                    {repo.full_name}
                  </Link>
                  <Badge variant={repo.is_private ? "warning" : "muted"}>
                    {repo.is_private && <Lock className="h-3 w-3" />}
                    {repo.visibility}
                  </Badge>
                </div>
                <p className="text-xs text-[#A1A1AA] line-clamp-2">
                  {repo.description || "No description provided."}
                </p>
              </div>

              <div className="space-y-2 pt-2 border-t border-[#27272A] text-xs text-[#A1A1AA]">
                <div className="flex flex-wrap items-center gap-3">
                  {repo.language && <span className="text-[#FAFAFA]">{repo.language}</span>}
                  <span className="inline-flex items-center gap-1">
                    <Star className="h-3 w-3" /> {repo.stargazers_count}
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <GitFork className="h-3 w-3" /> {repo.forks_count}
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <GitBranch className="h-3 w-3" /> {repo.default_branch}
                  </span>
                </div>

                <div className="flex items-center justify-between text-[11px]">
                  <span>
                    {repo.open_issues_count} issues · {repo.open_prs_count} open PRs
                  </span>
                  <div className="flex items-center gap-2">
                    <span>Updated {formatRelativeTime(repo.pushed_at || repo.github_updated_at)}</span>
                    <a
                      href={repo.html_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-[#A1A1AA] hover:text-[#FAFAFA]"
                    >
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                </div>
                {repo.latest_commit && (
                  <div className="truncate rounded bg-[#09090B] px-2 py-1 text-[11px] text-[#A1A1AA]">
                    Latest:{" "}
                    <Link to={`/commits/${repo.latest_commit.sha}?repo_id=${repo.id}`} className="text-[#FAFAFA] hover:text-[#8B5CF6]">
                      {repo.latest_commit.message.split("\n")[0]}
                    </Link>
                  </div>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
