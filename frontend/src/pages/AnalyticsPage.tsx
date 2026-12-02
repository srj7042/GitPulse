import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BarChart3, Info } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import type { AnalyticsData } from "../types/github";
import { Card, EmptyState } from "../components/ui/Primitives";

const LANG_COLORS = ["#8B5CF6", "#22C55E", "#3B82F6", "#F59E0B", "#EC4899", "#14B8A6", "#6366F1", "#A1A1AA"];

export function AnalyticsPage() {
  const { selectedRepoId, dateFilter, lastRealtimeTick } = useAuth();
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [granularity, setGranularity] = useState<"daily" | "weekly" | "monthly">("daily");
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
      .getAnalytics(params)
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, [selectedRepoId, dateFilter, lastRealtimeTick]);

  if (loading) return <Card className="h-72 animate-pulse" children={null} />;

  if (!data || !data.has_data) {
    return (
      <EmptyState
        icon={BarChart3}
        title="No analytics data available"
        description="Synchronize your repositories to compute commit velocity, PR merge metrics, language distribution, and Actions reliability."
      />
    );
  }

  const commitSeries =
    granularity === "daily"
      ? data.daily_commits.map((d) => ({ label: d.date.slice(5), count: d.count }))
      : granularity === "weekly"
      ? data.weekly_commits.map((w) => ({ label: w.week, count: w.count }))
      : data.monthly_commits.map((m) => ({ label: m.month, count: m.count }));

  const maxHeatmap = Math.max(1, ...data.contribution_heatmap.map((d) => d.count));

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-lg font-semibold text-[#FAFAFA]">Developer Analytics</h1>
          <p className="text-xs text-[#A1A1AA]">
            Computed from synchronized Git commits, pull requests, and workflow runs
          </p>
        </div>
        <div className="flex gap-1">
          {(["daily", "weekly", "monthly"] as const).map((g) => (
            <button
              key={g}
              onClick={() => setGranularity(g)}
              className={`rounded-md border px-2.5 py-1 text-xs font-medium capitalize ${
                granularity === g
                  ? "border-[#8B5CF6] bg-[#8B5CF6]/15 text-[#FAFAFA]"
                  : "border-[#27272A] bg-[#141417] text-[#A1A1AA]"
              }`}
            >
              {g}
            </button>
          ))}
        </div>
      </div>

      <div className="flex items-start gap-2 rounded-lg border border-[#27272A] bg-[#101012] px-3.5 py-2.5 text-xs text-[#A1A1AA]">
        <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#8B5CF6]" />
        <span>
          Commit metrics reflect raw synchronized branch commits rather than GitHub&apos;s profile contribution graph.
          {!data.historical_complete && " Historical synchronization is incomplete; figures reflect synced history so far."}
        </span>
      </div>

      {/* Top KPIs */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Card className="p-4">
          <span className="text-xs text-[#A1A1AA]">PR Merge Rate</span>
          <div className="mt-1 text-2xl font-semibold text-[#FAFAFA]">
            {data.pr_merge_rate !== null ? `${data.pr_merge_rate}%` : "No closed PRs"}
          </div>
        </Card>
        <Card className="p-4">
          <span className="text-xs text-[#A1A1AA]">Avg PR Merge Time</span>
          <div className="mt-1 text-2xl font-semibold text-[#FAFAFA]">
            {data.avg_pr_merge_hours !== null ? `${data.avg_pr_merge_hours}h` : "—"}
          </div>
        </Card>
        <Card className="p-4">
          <span className="text-xs text-[#A1A1AA]">Actions Success Rate</span>
          <div className="mt-1 text-2xl font-semibold text-[#FAFAFA]">
            {data.actions_breakdown.success_rate !== null
              ? `${data.actions_breakdown.success_rate}%`
              : "No runs"}
          </div>
          <div className="mt-1 text-[11px] text-[#A1A1AA]">
            {data.actions_breakdown.success} passed · {data.actions_breakdown.failure} failed ·{" "}
            {data.actions_breakdown.cancelled} cancelled
          </div>
        </Card>
      </div>

      {/* Commit Velocity Chart */}
      <Card className="p-4">
        <h2 className="mb-3 text-sm font-medium text-[#FAFAFA] capitalize">
          {granularity} Commit Activity
        </h2>
        {commitSeries.length === 0 ? (
          <p className="py-8 text-center text-xs text-[#A1A1AA]">No commits in selected range.</p>
        ) : (
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={commitSeries}>
                <CartesianGrid stroke="#27272A" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="label" stroke="#A1A1AA" fontSize={11} />
                <YAxis stroke="#A1A1AA" fontSize={11} allowDecimals={false} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#141417", borderColor: "#27272A", fontSize: 12 }}
                />
                <Bar dataKey="count" fill="#8B5CF6" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </Card>

      {/* Weekday & Hour */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card className="p-4">
          <h2 className="mb-3 text-sm font-medium text-[#FAFAFA]">Commits by Weekday</h2>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.commits_by_weekday}>
                <CartesianGrid stroke="#27272A" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="day" stroke="#A1A1AA" fontSize={11} />
                <YAxis stroke="#A1A1AA" fontSize={11} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: "#141417", borderColor: "#27272A", fontSize: 12 }} />
                <Bar dataKey="count" fill="#22C55E" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-4">
          <h2 className="mb-3 text-sm font-medium text-[#FAFAFA]">Commits by Hour (UTC)</h2>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.commits_by_hour}>
                <CartesianGrid stroke="#27272A" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="hour" stroke="#A1A1AA" fontSize={10} interval={3} />
                <YAxis stroke="#A1A1AA" fontSize={11} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: "#141417", borderColor: "#27272A", fontSize: 12 }} />
                <Bar dataKey="count" fill="#8B5CF6" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Language distribution, Active repos, Active contributors */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card className="p-4">
          <h2 className="mb-3 text-sm font-medium text-[#FAFAFA]">Language Distribution</h2>
          {data.language_distribution.length === 0 ? (
            <p className="py-8 text-center text-xs text-[#A1A1AA]">No language metadata.</p>
          ) : (
            <>
              <div className="h-44">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={data.language_distribution}
                      dataKey="percentage"
                      nameKey="language"
                      innerRadius={38}
                      outerRadius={66}
                      paddingAngle={2}
                    >
                      {data.language_distribution.map((_, idx) => (
                        <Cell key={idx} fill={LANG_COLORS[idx % LANG_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ backgroundColor: "#141417", borderColor: "#27272A", fontSize: 12 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-2 space-y-1 text-xs">
                {data.language_distribution.map((l, idx) => (
                  <div key={l.language} className="flex items-center justify-between">
                    <span className="flex items-center gap-2 text-[#FAFAFA]">
                      <span
                        className="h-2.5 w-2.5 rounded-sm"
                        style={{ backgroundColor: LANG_COLORS[idx % LANG_COLORS.length] }}
                      />
                      {l.language}
                    </span>
                    <span className="text-[#A1A1AA]">{l.percentage}%</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </Card>

        <Card className="p-4">
          <h2 className="mb-3 text-sm font-medium text-[#FAFAFA]">Most Active Repositories</h2>
          <div className="space-y-2 text-xs">
            {data.most_active_repositories.length === 0 ? (
              <p className="text-[#A1A1AA]">No repository commit data.</p>
            ) : (
              data.most_active_repositories.map((r) => (
                <div key={r.repository_id} className="flex items-center justify-between">
                  <span className="truncate text-[#FAFAFA]">{r.full_name}</span>
                  <span className="font-mono text-[#8B5CF6]">{r.commits}</span>
                </div>
              ))
            )}
          </div>
        </Card>

        <Card className="p-4">
          <h2 className="mb-3 text-sm font-medium text-[#FAFAFA]">Most Active Contributors</h2>
          <div className="space-y-2 text-xs">
            {data.most_active_contributors.length === 0 ? (
              <p className="text-[#A1A1AA]">No contributor data.</p>
            ) : (
              data.most_active_contributors.map((c) => (
                <div key={c.contributor} className="flex items-center justify-between">
                  <span className="truncate text-[#FAFAFA]">{c.contributor}</span>
                  <span className="font-mono text-[#22C55E]">{c.commits}</span>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>

      {/* Commit Heatmap */}
      <Card className="p-4">
        <h2 className="mb-3 text-sm font-medium text-[#FAFAFA]">Synchronized Commit Heatmap</h2>
        {data.contribution_heatmap.length === 0 ? (
          <p className="text-xs text-[#A1A1AA]">No commit dates available.</p>
        ) : (
          <div className="flex flex-wrap gap-1">
            {data.contribution_heatmap.map((cell) => {
              const ratio = cell.count / maxHeatmap;
              const bg =
                ratio > 0.75
                  ? "bg-[#8B5CF6]"
                  : ratio > 0.4
                  ? "bg-[#8B5CF6]/70"
                  : ratio > 0.15
                  ? "bg-[#8B5CF6]/40"
                  : "bg-[#8B5CF6]/20";
              return (
                <div
                  key={cell.date}
                  title={`${cell.date}: ${cell.count} commit(s)`}
                  className={`h-3 w-3 rounded-[2px] ${bg}`}
                />
              );
            })}
          </div>
        )}
      </Card>
    </div>
  );
}
