import React from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  BarChart3,
  CircleDot,
  FolderGit2,
  GitCommitHorizontal,
  GitPullRequest,
  LayoutDashboard,
  PanelLeftClose,
  PanelLeftOpen,
  PlayCircle,
  Puzzle,
  Settings,
  Tag,
  X,
} from "lucide-react";
import { cn } from "../../lib/utils";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/activity", label: "Live Activity", icon: Activity },
  { to: "/commits", label: "Commits", icon: GitCommitHorizontal },
  { to: "/pull-requests", label: "Pull Requests", icon: GitPullRequest },
  { to: "/actions", label: "Actions", icon: PlayCircle },
  { to: "/repositories", label: "Repositories", icon: FolderGit2 },
  { to: "/issues", label: "Issues", icon: CircleDot },
  { to: "/releases", label: "Releases", icon: Tag },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/extension", label: "Extension", icon: Puzzle },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar({
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
}: {
  collapsed: boolean;
  onToggleCollapse: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}) {
  const navContent = (isMobile = false) => (
    <div className="flex h-full flex-col bg-[#101012] border-r border-[#27272A]">
      <div className="flex h-14 items-center justify-between border-b border-[#27272A] px-3">
        <div className="flex items-center gap-2.5 overflow-hidden">
          <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md border border-[#27272A] bg-[#141417]">
            <Activity className="h-4 w-4 text-[#8B5CF6]" />
          </div>
          {(!collapsed || isMobile) && (
            <span className="text-sm font-semibold tracking-tight text-[#FAFAFA]">GitPulse</span>
          )}
        </div>
        {isMobile ? (
          <button
            onClick={onCloseMobile}
            className="rounded p-1 text-[#A1A1AA] hover:bg-[#1C1C21] hover:text-[#FAFAFA]"
            aria-label="Close navigation"
          >
            <X className="h-4 w-4" />
          </button>
        ) : (
          <button
            onClick={onToggleCollapse}
            className="rounded p-1 text-[#A1A1AA] hover:bg-[#1C1C21] hover:text-[#FAFAFA]"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
          </button>
        )}
      </div>

      <nav className="flex-1 space-y-0.5 overflow-y-auto p-2">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              onClick={isMobile ? onCloseMobile : undefined}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-2.5 rounded-md px-2.5 py-2 text-xs font-medium transition-colors",
                  isActive
                    ? "bg-[#1C1C21] text-[#FAFAFA] border border-[#27272A]"
                    : "text-[#A1A1AA] hover:bg-[#141417] hover:text-[#FAFAFA] border border-transparent"
                )
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              {(!collapsed || isMobile) && <span>{item.label}</span>}
            </NavLink>
          );
        })}
      </nav>
    </div>
  );

  return (
    <>
      <aside className={cn("hidden md:block shrink-0 transition-all duration-150", collapsed ? "w-14" : "w-56")}>
        <div className="sticky top-0 h-screen">{navContent(false)}</div>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div className="fixed inset-0 bg-black/70" onClick={onCloseMobile} />
          <div className="relative z-10 w-60 h-full">{navContent(true)}</div>
        </div>
      )}
    </>
  );
}
