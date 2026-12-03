# GitPulse — Personal GitHub Command Center

GitPulse is a personal GitHub command center built with **React + TypeScript + Vite + Tailwind CSS**, **FastAPI**, **Supabase PostgreSQL**, **GitHub App Integration**, **GitHub Webhooks**, and **Supabase Realtime**, plus a **Manifest V3 Browser Extension**.

Connect your GitHub account once—GitPulse automatically discovers all accessible personal, private, and organization repositories, synchronizes historical data, and streams live updates via verified webhooks.

---

## Key Features

- **Zero Manual Setup**: 1-click GitHub App connection from the dashboard; repositories, branches, commits, PRs, issues, Actions, and releases are discovered automatically.
- **No Fake Data**: Every metric, chart, and feed item comes strictly from synchronized GitHub API data and signature-verified webhook events.
- **Live Commit Explorer**: Search commit messages/SHAs, filter by repository, author, branch, and date, view Git author vs. GitHub committer/pusher, verification status, parent commits, associated PRs, and full file diffs.
- **Pull Request Center**: Filter by Open, Closed, Merged, Draft, Awaiting Review, and Created by Me; inspect review status, mergeability, and diff stats.
- **GitHub Actions Monitor**: Track workflow runs, job statuses, execution durations, recent failures, and re-run failed jobs.
- **Developer Analytics**: Daily/weekly/monthly commit charts, weekday & hour heatmaps, language distribution, PR merge rate & average merge time, and Actions success rate.
- **Live Activity & Notifications**: Signature-verified (`X-Hub-Signature-256`) webhook receiver with `X-GitHub-Delivery` deduplication and Supabase Realtime UI updates.
- **Browser Extension (Chrome / Edge / Brave)**: Manifest V3 extension with live unread notification badge, GitHub.com repository context banner, and quick Overview/Commits/PRs/Actions popup.

---

## Quick Start (One-Line Command)

- **macOS / Linux**:
  ```bash
  ./start.sh
  ```
- **Windows**:
  ```bat
  start.bat
  ```

Open `http://127.0.0.1:5173` and click **Setup & Connect GitHub (1-Click)** directly from the dashboard.

---

## Browser Extension Download & Install

- **Direct Download**: [**Download gitpulse-extension.zip**](https://github.com/srj7042/GitPulse/raw/main/downloads/gitpulse-extension.zip)
- **From Dashboard**: Open the **Extension** tab in the sidebar and click **Download Extension (.zip)**.

1. Unzip `gitpulse-extension.zip` (or use the [`extension/`](extension) folder directly).
2. Open `chrome://extensions` (or `edge://extensions`) and enable **Developer mode**.
3. Click **Load unpacked** and select the unzipped folder.

---

## Production & Database

- Run [`supabase/migrations/0001_initial_schema.sql`](supabase/migrations/0001_initial_schema.sql) in Supabase SQL Editor for PostgreSQL schema, RLS policies, and Realtime.
- See [DEPLOYMENT.md](DEPLOYMENT.md) for Vercel (frontend), Render (backend), and Supabase deployment instructions.

---

## Tests

```bash
# Backend
cd backend && .venv/bin/pytest -v

# Frontend
cd frontend && npm run build
```
