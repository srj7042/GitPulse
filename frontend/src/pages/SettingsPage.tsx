import React, { useState } from "react";
import { Github, RefreshCw, ShieldCheck, Unplug } from "lucide-react";
import { api } from "../lib/api";
import { isSupabaseRealtimeConfigured } from "../lib/supabase";
import { useAuth } from "../context/AuthContext";
import { formatDateTime } from "../lib/utils";
import { Badge, Button, Card } from "../components/ui/Primitives";

export function SettingsPage() {
  const {
    user,
    installations,
    syncStatus,
    realtimeConnected,
    triggerSync,
    disconnect,
  } = useAuth();
  const [busy, setBusy] = useState(false);

  const handleInstallMore = async () => {
    setBusy(true);
    try {
      const { url } = await api.getGitHubInstallUrl();
      window.location.href = url;
    } finally {
      setBusy(false);
    }
  };

  const handleRetrySync = async () => {
    setBusy(true);
    try {
      await api.retrySync();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-lg font-semibold text-[#FAFAFA]">Settings &amp; Connections</h1>
        <p className="text-xs text-[#A1A1AA]">
          Manage your GitHub App installations, synchronization engine, and realtime status
        </p>
      </div>

      {/* Connected Account */}
      <Card className="p-5 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            {user?.avatar_url && (
              <img src={user.avatar_url} alt={user.github_username} className="h-10 w-10 rounded-full" />
            )}
            <div>
              <div className="text-sm font-semibold text-[#FAFAFA]">
                {user?.name || user?.github_username}
              </div>
              <div className="text-xs text-[#A1A1AA]">@{user?.github_username}</div>
            </div>
          </div>
          <Button variant="danger" size="sm" onClick={disconnect}>
            <Unplug className="h-3.5 w-3.5" />
            Disconnect GitHub
          </Button>
        </div>
      </Card>

      {/* Installations */}
      <Card className="p-5 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-medium text-[#FAFAFA]">GitHub App Installations</h2>
            <p className="text-xs text-[#A1A1AA]">
              Personal and organization accounts authorized for repository discovery
            </p>
          </div>
          <Button variant="secondary" size="sm" onClick={handleInstallMore} disabled={busy}>
            <Github className="h-3.5 w-3.5" />
            Configure / Reconnect
          </Button>
        </div>

        {installations.length === 0 ? (
          <p className="text-xs text-[#A1A1AA]">No active GitHub App installations found.</p>
        ) : (
          <div className="divide-y divide-[#27272A] rounded-md border border-[#27272A]">
            {installations.map((inst) => (
              <div key={inst.id} className="flex items-center justify-between p-3 text-xs">
                <div>
                  <div className="font-medium text-[#FAFAFA]">
                    {inst.account_login} ({inst.account_type})
                  </div>
                  <div className="text-[#A1A1AA]">
                    Installation #{inst.installation_id} · Repos: {inst.repository_selection}
                  </div>
                </div>
                <Badge variant={inst.status === "active" ? "success" : "danger"}>
                  {inst.status}
                </Badge>
              </div>
            ))}
          </div>
        )}
      </Card>

      {/* Synchronization Status */}
      <Card className="p-5 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-medium text-[#FAFAFA]">Synchronization Engine</h2>
            <p className="text-xs text-[#A1A1AA]">
              Last synced: {formatDateTime(syncStatus?.last_synced_at)}
            </p>
          </div>
          <div className="flex gap-2">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => triggerSync(true)}
              disabled={syncStatus?.state === "syncing"}
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Incremental Sync
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={handleRetrySync}
              disabled={syncStatus?.state === "syncing" || busy}
            >
              Full Resync
            </Button>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
          <div className="rounded border border-[#27272A] bg-[#09090B] p-2.5">
            <span className="text-[#A1A1AA]">State</span>
            <div className="mt-0.5 font-medium text-[#FAFAFA]">{syncStatus?.state || "idle"}</div>
          </div>
          <div className="rounded border border-[#27272A] bg-[#09090B] p-2.5">
            <span className="text-[#A1A1AA]">Repositories</span>
            <div className="mt-0.5 font-medium text-[#FAFAFA]">
              {syncStatus?.repos_synced ?? 0} / {syncStatus?.repos_total ?? 0}
            </div>
          </div>
          <div className="rounded border border-[#27272A] bg-[#09090B] p-2.5">
            <span className="text-[#A1A1AA]">Commits Synced</span>
            <div className="mt-0.5 font-medium text-[#FAFAFA]">{syncStatus?.commits_synced ?? 0}</div>
          </div>
          <div className="rounded border border-[#27272A] bg-[#09090B] p-2.5">
            <span className="text-[#A1A1AA]">Historical</span>
            <div className="mt-0.5 font-medium text-[#FAFAFA]">
              {syncStatus?.historical_complete ? "Complete" : "Incomplete"}
            </div>
          </div>
        </div>
        {syncStatus?.error_message && (
          <div className="rounded border border-[#EF4444]/30 bg-[#EF4444]/10 p-3 text-xs text-[#EF4444]">
            {syncStatus.error_message}
          </div>
        )}
      </Card>

      {/* Realtime */}
      <Card className="p-5 flex items-center justify-between text-xs">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-[#8B5CF6]" />
          <div>
            <div className="font-medium text-[#FAFAFA]">Supabase Realtime</div>
            <div className="text-[#A1A1AA]">
              {isSupabaseRealtimeConfigured
                ? "Configured for instant webhook UI updates"
                : "Set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY to enable live push updates"}
            </div>
          </div>
        </div>
        <Badge variant={realtimeConnected ? "success" : "muted"}>
          {realtimeConnected ? "Connected" : "Standby"}
        </Badge>
      </Card>
    </div>
  );
}
