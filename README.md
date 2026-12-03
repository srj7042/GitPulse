# GitPulse — Personal GitHub Command Center

GitPulse is a full-stack personal GitHub command center built with **React + TypeScript + Vite + Tailwind CSS**, **FastAPI**, **Supabase PostgreSQL**, **GitHub App Integration**, **GitHub Webhooks**, and **Supabase Realtime**.

Connect your GitHub account once—GitPulse automatically discovers all accessible personal, private, and organization repositories, synchronizes historical data, and streams live updates via verified webhooks.

---

## Key Features

- **Zero Manual Setup**: Connect via GitHub App OAuth/installation flow; repositories, branches, commits, PRs, issues, Actions, and releases are discovered automatically.
- **No Fake Data**: Every metric, chart, and feed item is computed strictly from synchronized GitHub API data and signature-verified webhook events.
- **Live Commit Explorer**: Search commit messages/SHAs, filter by repository, author, branch, and date, view Git author vs. GitHub committer/pusher, verification status, parent commits, associated PRs, and full file diffs.
- **Pull Request Center**: Filter by Open, Closed, Merged, Draft, Awaiting Review, and Created by Me; inspect review status, mergeability, and diff stats.
- **GitHub Actions Monitor**: Track workflow runs, job statuses, execution durations, recent failures, and re-run failed jobs.
- **Developer Analytics**: Daily/weekly/monthly commit charts, weekday & hour heatmaps, language distribution, PR merge rate & average merge time, and Actions success rate.
- **Live Activity & Notifications**: Signature-verified (`X-Hub-Signature-256`) webhook receiver with `X-GitHub-Delivery` deduplication and Supabase Realtime UI updates.
- **Browser Extension (Chrome / Edge / Brave)**: Manifest V3 extension with live unread notification badge, GitHub.com repository context banner, and quick Overview/Commits/PRs/Actions popup.

---

## Browser Extension Download & Install

- **Direct Download from GitHub**: [**Download gitpulse-extension.zip**](https://github.com/srj7042/GitPulse/raw/main/downloads/gitpulse-extension.zip)
- **Or from your GitPulse Dashboard**: Open the **Extension** tab in the sidebar and click **Download Extension (.zip)**.

### Install in Chrome / Edge / Brave
1. Unzip `gitpulse-extension.zip` (or use the [`extension/`](extension) folder directly).
2. Open `chrome://extensions` (or `edge://extensions`) and enable **Developer mode**.
3. Click **Load unpacked** and select the unzipped folder.

---

## Quick Start (One-Line Command)

Start both the FastAPI backend and Vite frontend together:

- **macOS / Linux**:
  ```bash
  ./start.sh
  ```
- **Windows**:
  ```bat
  start.bat
  ```

Then open `http://127.0.0.1:5173` and click **Setup & Connect GitHub (1-Click)** directly from the dashboard.

---

## Local Development Setup

### 1. Create a GitHub App

In GitHub (**Settings → Developer settings → GitHub Apps → New GitHub App**):

- **Callback URL**: `http://127.0.0.1:8000/api/auth/github/callback`
- **Setup URL (optional)**: `http://127.0.0.1:8000/api/auth/github/callback`
- **Webhook URL**: `https://<your-public-tunnel-or-backend>/api/webhooks/github`
- **Webhook Secret**: Generate a strong secret (`GITHUB_WEBHOOK_SECRET`)
- **Minimum Required Repository Permissions**:
  - **Metadata**: Read-only
  - **Contents**: Read-only
  - **Pull requests**: Read-only
  - **Issues**: Read-only
  - **Actions**: Read & write (required for re-running failed workflows; Read-only if you only need monitoring)
- **Subscribe to Events**:
  - `push`, `pull_request`, `pull_request_review`, `issues`, `issue_comment`, `workflow_run`, `release`, `create`, `delete`, `installation`, `installation_repositories`

Generate a **Private Key (`.pem`)** and note the **App ID**, **App Slug**, **Client ID**, and **Client Secret**.

### 2. Database Setup (Supabase PostgreSQL)

1. Create a Supabase project.
2. Run [`supabase/migrations/0001_initial_schema.sql`](supabase/migrations/0001_initial_schema.sql) in the Supabase SQL Editor (or via `psql`).
3. Copy your PostgreSQL connection string (`DATABASE_URL`) and Supabase `VITE_SUPABASE_URL` / `VITE_SUPABASE_ANON_KEY`.

### 3. Backend Setup

```bash
cd backend
cp .env.example .env
# Fill in SESSION_SECRET, ENCRYPTION_KEY, DATABASE_URL, and GitHub App credentials
uv venv .venv
uv pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
### 4. Frontend Setup

```bash
cd frontend
cp .env.example .env
# Set VITE_API_URL=http://127.0.0.1:8000 and Supabase keys
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

---

## Running Tests

### Backend Tests
```bash
cd backend
.venv/bin/pytest -v
```

### Frontend Typecheck & Production Build
```bash
cd frontend
npm run build
```