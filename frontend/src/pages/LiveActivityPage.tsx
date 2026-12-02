import React, { useEffect, useState } from "react";
import { Activity, ExternalLink, ShieldCheck } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { formatRelativeTime } from "../lib/utils";
import type { ActivityEvent } from "../types/github";
import { Badge, Card, EmptyState } from "../components/ui/Primitives";

export function LiveActivityPage() {
  const { selectedRepoId, lastRealtimeTick, realtimeConnected } = useAuth();
  const [events, setEvents] = useState<ActivityEvent[]>([]);
  const [eventType, setEventType] = useState("all");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const params = new URLSearchParams();
    if (selectedRepoId) params.set("repo_id", selectedRepoId);
    if (eventType !== "all") params.set("event_type", eventType);
    setLoading(true);
    api
      .getActivity(params)
      .then(setEvents)
      .catch(() => setEvents([]))
      .finally(() => setLoading(false));
  }, [selectedRepoId, eventType, lastRealtimeTick]);

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-lg font-semibold text-[#FAFAFA]">Live Activity Feed</h1>
          <p className="text-xs text-[#A1A1AA]">
            Signature-verified GitHub webhook events streamed via Supabase Realtime
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={realtimeConnected ? "success" : "muted"}>
            {realtimeConnected ? "Realtime Subscribed" : "Polling / Webhook Ready"}
          </Badge>
          <select
            value={eventType}
            onChange={(e) => setEventType(e.target.value)}
            className="h-8 rounded-md border border-[#27272A] bg-[#141417] px-2.5 text-xs text-[#FAFAFA]"
          >
            <option value="all">All events</option>
            <option value="push">Push</option>
            <option value="pull_request">Pull requests</option>
            <option value="pull_request_review">PR reviews</option>
            <option value="issues">Issues</option>
            <option value="issue_comment">Issue comments</option>
            <option value="workflow_run">Workflow runs</option>
            <option value="release">Releases</option>
          </select>
        </div>
      </div>

      {loading ? (
        <Card className="h-48 animate-pulse" children={null} />
      ) : events.length === 0 ? (
        <EmptyState
          icon={Activity}
          title="No verified webhook events yet"
          description="Once GitHub delivers verified webhook events (push, PR, issues, workflow runs, releases) to your backend receiver, they will appear here in real time."
        />
      ) : (
        <Card className="divide-y divide-[#27272A]">
          {events.map((ev) => (
            <div key={ev.id} className="flex items-start justify-between gap-4 p-4 text-xs">
              <div className="flex items-start gap-3 min-w-0">
                {ev.actor_avatar_url ? (
                  <img src={ev.actor_avatar_url} alt={ev.actor_username || ""} className="h-7 w-7 rounded-full" />
                ) : (
                  <div className="flex h-7 w-7 items-center justify-center rounded-full bg-[#1C1C21] text-[#A1A1AA]">
                    <Activity className="h-3.5 w-3.5" />
                  </div>
                )}
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant="accent">{ev.event_type}</Badge>
                    {ev.is_verified_webhook && (
                      <Badge variant="success">
                        <ShieldCheck className="h-3 w-3" />
                        Verified
                      </Badge>
                    )}
                    <span className="font-medium text-[#FAFAFA]">{ev.title}</span>
                  </div>
                  {ev.summary && <p className="mt-1 text-[#A1A1AA] line-clamp-2">{ev.summary}</p>}
                  <div className="mt-1 text-[11px] text-[#A1A1AA]">
                    {ev.actor_username ? `@${ev.actor_username}` : "system"} · {formatRelativeTime(ev.occurred_at)}
                  </div>
                </div>
              </div>
              {ev.html_url && (
                <a
                  href={ev.html_url}
                  target="_blank"
                  rel="noreferrer"
                  className="shrink-0 text-[#A1A1AA] hover:text-[#FAFAFA]"
                >
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              )}
            </div>
          ))}
        </Card>
      )}
    </div>
  );
}
