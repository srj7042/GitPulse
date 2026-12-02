import React, { useEffect, useState } from "react";
import { ExternalLink, Tag } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { formatDateTime } from "../lib/utils";
import type { Release } from "../types/github";
import { Badge, Card, EmptyState } from "../components/ui/Primitives";

export function ReleasesPage() {
  const { selectedRepoId, lastRealtimeTick } = useAuth();
  const [releases, setReleases] = useState<Release[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const params = new URLSearchParams();
    if (selectedRepoId) params.set("repo_id", selectedRepoId);
    setLoading(true);
    api
      .getReleases(params)
      .then(setReleases)
      .catch(() => setReleases([]))
      .finally(() => setLoading(false));
  }, [selectedRepoId, lastRealtimeTick]);

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-lg font-semibold text-[#FAFAFA]">Releases</h1>
        <p className="text-xs text-[#A1A1AA]">
          Published tags, changelogs, and prerelease status across repositories
        </p>
      </div>

      {loading ? (
        <Card className="h-56 animate-pulse" children={null} />
      ) : releases.length === 0 ? (
        <EmptyState
          icon={Tag}
          title="No releases found"
          description="No GitHub releases have been published in your synchronized repositories."
        />
      ) : (
        <div className="space-y-3">
          {releases.map((rel) => (
            <Card key={rel.id} className="p-4 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="accent">{rel.tag_name}</Badge>
                  <span className="text-sm font-semibold text-[#FAFAFA]">
                    {rel.name || rel.tag_name}
                  </span>
                  {rel.is_prerelease && <Badge variant="warning">Prerelease</Badge>}
                  {rel.is_draft && <Badge variant="muted">Draft</Badge>}
                </div>
                <a
                  href={rel.html_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-xs text-[#8B5CF6] hover:underline"
                >
                  Open Release <ExternalLink className="h-3 w-3" />
                </a>
              </div>

              <div className="text-xs text-[#A1A1AA]">
                <span className="font-medium text-[#FAFAFA]">{rel.repository_full_name}</span> ·{" "}
                {rel.author_username ? `@${rel.author_username}` : "unknown"} ·{" "}
                {formatDateTime(rel.published_at || rel.github_created_at)}
              </div>

              {rel.body && (
                <pre className="max-h-48 overflow-y-auto whitespace-pre-wrap rounded-md border border-[#27272A] bg-[#09090B] p-3 font-sans text-xs text-[#A1A1AA]">
                  {rel.body}
                </pre>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
