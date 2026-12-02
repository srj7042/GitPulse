import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Bell,
  Calendar,
  CheckCheck,
  FolderGit2,
  LogOut,
  Menu,
  RefreshCw,
  Search,
  Wifi,
} from "lucide-react";
import { api } from "../../lib/api";
import { useAuth } from "../../context/AuthContext";
import { formatRelativeTime } from "../../lib/utils";
import { Sidebar } from "./Sidebar";
import { Badge } from "../ui/Primitives";

export function AppShell({ children }: { children: React.ReactNode }) {
  const {
    user,
    repositories,
    notifications,
    syncStatus,
    selectedRepoId,
    setSelectedRepoId,
    dateFilter,
    setDateFilter,
    realtimeConnected,
    refreshNotifications,
    triggerSync,
    logout,
  } = useAuth();

  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<any>(null);
  const [searchOpen, setSearchOpen] = useState(false);

  const [notifOpen, setNotifOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  useEffect(() => {
    const trimmed = searchQuery.trim();
    if (!trimmed) {
      setSearchResults(null);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await api.globalSearch(trimmed);
        setSearchResults(res);
        setSearchOpen(true);
      } catch {
        // ignore
      }
    }, 250);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  const handleMarkRead = async (id: string) => {
    await api.markNotificationRead(id);
    await refreshNotifications();
  };

  const handleMarkAllRead = async () => {
    await api.markAllNotificationsRead();
    await refreshNotifications();
  };

  return (
    <div className="flex min-h-screen bg-[#09090B] text-[#FAFAFA]">
      <Sidebar
        collapsed={collapsed}
        onToggleCollapse={() => setCollapsed((c) => !c)}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-3 border-b border-[#27272A] bg-[#09090B]/95 px-4 backdrop-blur-sm">
          <div className="flex items-center gap-2.5 flex-1 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded p-1.5 text-[#A1A1AA] hover:bg-[#141417] hover:text-[#FAFAFA] md:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-4 w-4" />
            </button>

            {/* Global Search */}
            <div className="relative w-full max-w-sm">
              <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#A1A1AA]" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onFocus={() => searchResults && setSearchOpen(true)}
                placeholder="Search repos, commits, SHAs, PRs, issues..."
                className="h-8 w-full rounded-md border border-[#27272A] bg-[#141417] pl-8 pr-3 text-xs text-[#FAFAFA] placeholder-[#A1A1AA] focus:border-[#8B5CF6] focus:outline-none"
              />
              {searchOpen && searchResults && (
                <>
                  <div className="fixed inset-0 z-10" onClick={() => setSearchOpen(false)} />
                  <div className="absolute left-0 right-0 top-10 z-20 max-h-96 overflow-y-auto rounded-lg border border-[#27272A] bg-[#141417] p-2 shadow-xl">
                    {searchResults.repositories?.length > 0 && (
                      <div className="mb-2">
                        <div className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-[#A1A1AA]">
                          Repositories
                        </div>
                        {searchResults.repositories.map((r: any) => (
                          <button
                            key={r.id}
                            onClick={() => {
                              setSearchOpen(false);
                              navigate(`/repositories/${r.id}`);
                            }}
                            className="flex w-full items-center justify-between rounded px-2 py-1.5 text-left text-xs hover:bg-[#1C1C21]"
                          >
                            <span>{r.full_name}</span>
                            {r.language && <span className="text-[#A1A1AA]">{r.language}</span>}
                          </button>
                        ))}
                      </div>
                    )}
                    {searchResults.commits?.length > 0 && (
                      <div className="mb-2">
                        <div className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-[#A1A1AA]">
                          Commits
                        </div>
                        {searchResults.commits.map((c: any) => (
                          <button
                            key={c.id}
                            onClick={() => {
                              setSearchOpen(false);
                              navigate(`/commits/${c.sha}`);
                            }}
                            className="flex w-full items-center justify-between gap-2 rounded px-2 py-1.5 text-left text-xs hover:bg-[#1C1C21]"
                          >
                            <span className="truncate">{c.message}</span>
                            <span className="shrink-0 font-mono text-[11px] text-[#8B5CF6]">
                              {c.sha.slice(0, 7)}
                            </span>
                          </button>
                        ))}
                      </div>
                    )}
                    {searchResults.pull_requests?.length > 0 && (
                      <div className="mb-2">
                        <div className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-[#A1A1AA]">
                          Pull Requests
                        </div>
                        {searchResults.pull_requests.map((p: any) => (
                          <button
                            key={p.id}
                            onClick={() => {
                              setSearchOpen(false);
                              navigate("/pull-requests");
                            }}
                            className="flex w-full items-center justify-between gap-2 rounded px-2 py-1.5 text-left text-xs hover:bg-[#1C1C21]"
                          >
                            <span className="truncate">
                              #{p.number} {p.title}
                            </span>
                            <span className="shrink-0 text-[11px] text-[#A1A1AA]">{p.state}</span>
                          </button>
                        ))}
                      </div>
                    )}
                    {searchResults.issues?.length > 0 && (
                      <div className="mb-2">
                        <div className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-[#A1A1AA]">
                          Issues
                        </div>
                        {searchResults.issues.map((i: any) => (
                          <button
                            key={i.id}
                            onClick={() => {
                              setSearchOpen(false);
                              navigate("/issues");
                            }}
                            className="flex w-full items-center justify-between gap-2 rounded px-2 py-1.5 text-left text-xs hover:bg-[#1C1C21]"
                          >
                            <span className="truncate">
                              #{i.number} {i.title}
                            </span>
                            <span className="shrink-0 text-[11px] text-[#A1A1AA]">{i.state}</span>
                          </button>
                        ))}
                      </div>
                    )}
                    {!searchResults.repositories?.length &&
                      !searchResults.commits?.length &&
                      !searchResults.pull_requests?.length &&
                      !searchResults.issues?.length && (
                        <div className="px-2 py-3 text-center text-xs text-[#A1A1AA]">
                          No matching results found.
                        </div>
                      )}
                  </div>
                </>
              )}
            </div>

            {/* Repo filter */}
            <div className="hidden lg:flex items-center gap-1.5">
              <FolderGit2 className="h-3.5 w-3.5 text-[#A1A1AA]" />
              <select
                value={selectedRepoId}
                onChange={(e) => setSelectedRepoId(e.target.value)}
                className="h-8 rounded-md border border-[#27272A] bg-[#141417] px-2 text-xs text-[#FAFAFA] focus:border-[#8B5CF6] focus:outline-none"
                aria-label="Filter by repository"
              >
                <option value="">All repositories ({repositories.length})</option>
                {repositories.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.full_name}
                  </option>
                ))}
              </select>
            </div>

            {/* Date range filter */}
            <div className="hidden xl:flex items-center gap-1.5">
              <Calendar className="h-3.5 w-3.5 text-[#A1A1AA]" />
              <select
                value={dateFilter.preset}
                onChange={(e) =>
                  setDateFilter({
                    ...dateFilter,
                    preset: e.target.value as any,
                  })
                }
                className="h-8 rounded-md border border-[#27272A] bg-[#141417] px-2 text-xs text-[#FAFAFA] focus:border-[#8B5CF6] focus:outline-none"
                aria-label="Date range filter"
              >
                <option value="7d">Last 7 days</option>
                <option value="30d">Last 30 days</option>
                <option value="90d">Last 90 days</option>
                <option value="1y">Last year</option>
                <option value="all">All time</option>
                <option value="custom">Custom range</option>
              </select>
              {dateFilter.preset === "custom" && (
                <div className="flex items-center gap-1">
                  <input
                    type="date"
                    value={dateFilter.startDate || ""}
                    onChange={(e) => setDateFilter({ ...dateFilter, startDate: e.target.value })}
                    className="h-8 rounded-md border border-[#27272A] bg-[#141417] px-2 text-xs text-[#FAFAFA]"
                  />
                  <input
                    type="date"
                    value={dateFilter.endDate || ""}
                    onChange={(e) => setDateFilter({ ...dateFilter, endDate: e.target.value })}
                    className="h-8 rounded-md border border-[#27272A] bg-[#141417] px-2 text-xs text-[#FAFAFA]"
                  />
                </div>
              )}
            </div>
          </div>

          {/* Right actions */}
          <div className="flex items-center gap-2 shrink-0">
            {realtimeConnected && (
              <Badge variant="success" className="hidden sm:inline-flex">
                <Wifi className="h-3 w-3" />
                Live
              </Badge>
            )}

            <button
              onClick={() => triggerSync(true)}
              disabled={syncStatus?.state === "syncing"}
              className="flex h-8 items-center gap-1.5 rounded-md border border-[#27272A] bg-[#141417] px-2.5 text-xs text-[#A1A1AA] hover:text-[#FAFAFA] disabled:opacity-50"
              title={
                syncStatus?.last_synced_at
                  ? `Last synced ${formatRelativeTime(syncStatus.last_synced_at)}`
                  : "Synchronize GitHub data"
              }
            >
              <RefreshCw className={`h-3.5 w-3.5 ${syncStatus?.state === "syncing" ? "animate-spin text-[#8B5CF6]" : ""}`} />
              <span className="hidden sm:inline">
                {syncStatus?.state === "syncing" ? "Syncing..." : "Sync"}
              </span>
            </button>

            {/* Notifications */}
            <div className="relative">
              <button
                onClick={() => setNotifOpen((o) => !o)}
                className="relative flex h-8 w-8 items-center justify-center rounded-md border border-[#27272A] bg-[#141417] text-[#A1A1AA] hover:text-[#FAFAFA]"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-[#8B5CF6] px-1 text-[10px] font-semibold text-white">
                    {unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <>
                  <div className="fixed inset-0 z-10" onClick={() => setNotifOpen(false)} />
                  <div className="absolute right-0 top-10 z-20 w-80 rounded-lg border border-[#27272A] bg-[#141417] shadow-xl">
                    <div className="flex items-center justify-between border-b border-[#27272A] px-3 py-2">
                      <span className="text-xs font-medium text-[#FAFAFA]">Notifications</span>
                      {unreadCount > 0 && (
                        <button
                          onClick={handleMarkAllRead}
                          className="flex items-center gap-1 text-[11px] text-[#8B5CF6] hover:underline"
                        >
                          <CheckCheck className="h-3 w-3" />
                          Mark all read
                        </button>
                      )}
                    </div>
                    <div className="max-h-80 overflow-y-auto divide-y divide-[#27272A]">
                      {notifications.length === 0 ? (
                        <div className="p-4 text-center text-xs text-[#A1A1AA]">
                          No notifications yet.
                        </div>
                      ) : (
                        notifications.map((n) => (
                          <div
                            key={n.id}
                            className={`p-3 text-xs ${n.is_read ? "opacity-60" : "bg-[#1C1C21]/40"}`}
                          >
                            <div className="flex items-start justify-between gap-2">
                              <span className="font-medium text-[#FAFAFA]">{n.title}</span>
                              {!n.is_read && (
                                <button
                                  onClick={() => handleMarkRead(n.id)}
                                  className="shrink-0 text-[10px] text-[#8B5CF6] hover:underline"
                                >
                                  Read
                                </button>
                              )}
                            </div>
                            {n.message && <p className="mt-0.5 text-[#A1A1AA] line-clamp-2">{n.message}</p>}
                            <span className="mt-1 block text-[10px] text-[#A1A1AA]">
                              {formatRelativeTime(n.created_at)}
                            </span>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </>
              )}
            </div>

            {/* User Account Menu */}
            <div className="relative">
              <button
                onClick={() => setUserMenuOpen((o) => !o)}
                className="flex h-8 items-center gap-2 rounded-md border border-[#27272A] bg-[#141417] px-2 text-xs hover:bg-[#1C1C21]"
              >
                {user?.avatar_url ? (
                  <img src={user.avatar_url} alt={user.github_username} className="h-5 w-5 rounded-full" />
                ) : (
                  <div className="h-5 w-5 rounded-full bg-[#27272A]" />
                )}
                <span className="hidden sm:inline font-medium text-[#FAFAFA]">
                  @{user?.github_username}
                </span>
              </button>

              {userMenuOpen && (
                <>
                  <div className="fixed inset-0 z-10" onClick={() => setUserMenuOpen(false)} />
                  <div className="absolute right-0 top-10 z-20 w-48 rounded-lg border border-[#27272A] bg-[#141417] p-1 shadow-xl">
                    <button
                      onClick={() => {
                        setUserMenuOpen(false);
                        navigate("/settings");
                      }}
                      className="flex w-full items-center gap-2 rounded px-2.5 py-1.5 text-left text-xs text-[#FAFAFA] hover:bg-[#1C1C21]"
                    >
                      Settings &amp; Connection
                    </button>
                    <button
                      onClick={logout}
                      className="flex w-full items-center gap-2 rounded px-2.5 py-1.5 text-left text-xs text-[#EF4444] hover:bg-[#1C1C21]"
                    >
                      <LogOut className="h-3.5 w-3.5" />
                      Sign out
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 md:p-6">{children}</main>
      </div>
    </div>
  );
}
