import React from "react";
import { Bell, Download, GitCommitHorizontal, Globe, Puzzle, ShieldCheck } from "lucide-react";
import { Badge, Button, Card } from "../components/ui/Primitives";

const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export function ExtensionPage() {
  const downloadUrl = `${API_BASE}/api/extension/download`;

  return (
    <div className="max-w-3xl space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-lg font-semibold text-[#FAFAFA]">Browser Extension</h1>
            <Badge variant="accent">Manifest V3</Badge>
          </div>
          <p className="text-xs text-[#A1A1AA]">
            Access your GitPulse command center from any browser tab with live notification badges
          </p>
        </div>

        <a href={downloadUrl} download="gitpulse-extension.zip">
          <Button variant="primary">
            <Download className="h-4 w-4" />
            Download Extension (.zip)
          </Button>
        </a>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Card className="p-4 space-y-1.5">
          <div className="flex items-center gap-2 text-sm font-medium text-[#FAFAFA]">
            <Bell className="h-4 w-4 text-[#8B5CF6]" />
            Live Notification Badge
          </div>
          <p className="text-xs text-[#A1A1AA]">
            Polls your GitPulse backend every minute and shows unread workflow failures, PRs, and
            issue alerts on the toolbar icon.
          </p>
        </Card>

        <Card className="p-4 space-y-1.5">
          <div className="flex items-center gap-2 text-sm font-medium text-[#FAFAFA]">
            <Globe className="h-4 w-4 text-[#22C55E]" />
            GitHub.com Repo Context
          </div>
          <p className="text-xs text-[#A1A1AA]">
            Automatically detects when you are browsing a repository on github.com and shows open
            PR and issue counts.
          </p>
        </Card>

        <Card className="p-4 space-y-1.5">
          <div className="flex items-center gap-2 text-sm font-medium text-[#FAFAFA]">
            <GitCommitHorizontal className="h-4 w-4 text-[#8B5CF6]" />
            Quick Commits, PRs &amp; Actions
          </div>
          <p className="text-xs text-[#A1A1AA]">
            Browse recent commits, open pull requests, and workflow run statuses without leaving
            your current tab.
          </p>
        </Card>

        <Card className="p-4 space-y-1.5">
          <div className="flex items-center gap-2 text-sm font-medium text-[#FAFAFA]">
            <ShieldCheck className="h-4 w-4 text-[#22C55E]" />
            Secure Cookie Session
          </div>
          <p className="text-xs text-[#A1A1AA]">
            Uses your existing HttpOnly session cookie—no tokens or secrets are stored in extension
            storage.
          </p>
        </Card>
      </div>

      <Card className="p-5 space-y-3">
        <div className="flex items-center gap-2 text-sm font-medium text-[#FAFAFA]">
          <Puzzle className="h-4 w-4 text-[#8B5CF6]" />
          Installation Guide (Chrome / Edge / Brave)
        </div>
        <ol className="list-decimal list-inside space-y-2 text-xs text-[#A1A1AA]">
          <li>
            Click <strong className="text-[#FAFAFA]">Download Extension (.zip)</strong> above and
            unzip the downloaded folder.
          </li>
          <li>
            Open <code className="rounded bg-[#09090B] px-1.5 py-0.5 text-[#FAFAFA]">chrome://extensions</code>{" "}
            (or <code className="rounded bg-[#09090B] px-1.5 py-0.5 text-[#FAFAFA]">edge://extensions</code>)
            and enable <strong className="text-[#FAFAFA]">Developer mode</strong> in the top-right.
          </li>
          <li>
            Click <strong className="text-[#FAFAFA]">Load unpacked</strong> and select the unzipped
            extension folder (or the <code className="rounded bg-[#09090B] px-1.5 py-0.5 text-[#FAFAFA]">extension/</code>{" "}
            directory inside your local GitPulse repo).
          </li>
          <li>
            Pin the <strong className="text-[#FAFAFA]">GitPulse</strong> icon to your toolbar. If
            your backend runs on a custom URL, click the ⚙ icon in the extension popup to update it.
          </li>
        </ol>
      </Card>
    </div>
  );
}
