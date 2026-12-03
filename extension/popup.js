const DEFAULT_API_URL = "http://127.0.0.1:8000";
const DEFAULT_APP_URL = "http://127.0.0.1:5173";

let apiUrl = DEFAULT_API_URL;
let appUrl = DEFAULT_APP_URL;

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

async function loadSettings() {
  const data = await chrome.storage.sync.get({
    apiUrl: DEFAULT_API_URL,
    appUrl: DEFAULT_APP_URL,
  });
  apiUrl = (data.apiUrl || DEFAULT_API_URL).replace(/\/+$/, "");
  appUrl = (data.appUrl || DEFAULT_APP_URL).replace(/\/+$/, "");
  document.getElementById("input-api-url").value = apiUrl;
  document.getElementById("input-app-url").value = appUrl;
}

async function apiGet(path) {
  const res = await fetch(`${apiUrl}${path}`, { credentials: "include" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

async function apiPost(path) {
  const res = await fetch(`${apiUrl}${path}`, {
    method: "POST",
    credentials: "include",
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

async function detectActiveGitHubRepo() {
  try {
    const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
    const url = tabs[0]?.url || "";
    const match = url.match(/^https:\/\/github\.com\/([^/]+)\/([^/?#]+)/);
    if (!match) return null;
    return `${match[1]}/${match[2]}`;
  } catch {
    return null;
  }
}

function renderOverview(overview) {
  const container = document.getElementById("tab-overview");
  container.replaceChildren();

  const grid = el("div", "grid-2");
  const cards = [
    ["Repositories", overview.total_repositories],
    ["Total Commits", overview.total_commits],
    ["Open PRs", overview.open_pull_requests],
    ["Open Issues", overview.open_issues],
    ["Commits (7d)", overview.commits_this_week],
    [
      "Actions Pass Rate",
      overview.actions_success_rate !== null ? `${overview.actions_success_rate}%` : "No runs",
    ],
  ];
  for (const [label, val] of cards) {
    const card = el("div", "card");
    card.appendChild(el("div", "metric-label", label));
    card.appendChild(el("div", "metric-value", val));
    grid.appendChild(card);
  }
  container.appendChild(grid);

  if (overview.recent_workflow_failures?.length > 0) {
    const header = el("div", "metric-label", "Recent Workflow Failures");
    header.style.marginTop = "4px";
    container.appendChild(header);
    for (const run of overview.recent_workflow_failures.slice(0, 3)) {
      const item = el("div", "list-item");
      const top = el("div", "item-meta");
      top.appendChild(el("span", "badge danger", "Failed"));
      top.appendChild(el("span", "", run.repository_full_name));
      item.appendChild(top);
      item.appendChild(el("div", "item-title", `${run.workflow_name} #${run.run_number}`));
      const openLink = el("button", "link-btn", "View Logs on GitHub →");
      openLink.addEventListener("click", () => chrome.tabs.create({ url: run.html_url }));
      item.appendChild(openLink);
      container.appendChild(item);
    }
  }
}

function renderCommits(commitsPage) {
  const container = document.getElementById("tab-commits");
  container.replaceChildren();
  const items = commitsPage?.items || [];
  if (items.length === 0) {
    container.appendChild(el("div", "empty-desc", "No synchronized commits yet."));
    return;
  }
  for (const c of items.slice(0, 12)) {
    const item = el("div", "list-item");
    const firstLine = (c.message || "").split("\n")[0];
    item.appendChild(el("div", "item-title", firstLine));
    const meta = el("div", "item-meta");
    meta.appendChild(el("span", "", `${c.repository_name} · ${c.author_github_username || c.author_name}`));
    const shaBtn = el("button", "link-btn", c.sha.slice(0, 7));
    shaBtn.addEventListener("click", () =>
      chrome.tabs.create({ url: `${appUrl}/commits/${c.sha}?repo_id=${c.repository_id}` })
    );
    meta.appendChild(shaBtn);
    item.appendChild(meta);
    container.appendChild(item);
  }
}

function renderPRsAndCI(prs, runs) {
  const container = document.getElementById("tab-prs");
  container.replaceChildren();

  container.appendChild(el("div", "metric-label", `Open Pull Requests (${prs.length})`));
  if (prs.length === 0) {
    container.appendChild(el("div", "empty-desc", "No open pull requests."));
  } else {
    for (const pr of prs.slice(0, 5)) {
      const item = el("div", "list-item");
      item.appendChild(el("div", "item-title", `#${pr.number} ${pr.title}`));
      const meta = el("div", "item-meta");
      meta.appendChild(el("span", "", `${pr.repository_name} · @${pr.author_username}`));
      const link = el("button", "link-btn", "Open PR →");
      link.addEventListener("click", () => chrome.tabs.create({ url: pr.html_url }));
      meta.appendChild(link);
      item.appendChild(meta);
      container.appendChild(item);
    }
  }

  container.appendChild(el("div", "metric-label", "Recent Workflow Runs"));
  if (runs.length === 0) {
    container.appendChild(el("div", "empty-desc", "No workflow runs recorded."));
  } else {
    for (const run of runs.slice(0, 5)) {
      const item = el("div", "list-item");
      const meta = el("div", "item-meta");
      const badgeClass =
        run.conclusion === "success" ? "badge success" : run.conclusion === "failure" ? "badge danger" : "badge";
      meta.appendChild(el("span", badgeClass, run.conclusion || run.status));
      meta.appendChild(el("span", "", run.repository_name));
      item.appendChild(meta);
      item.appendChild(el("div", "item-title", `${run.workflow_name} #${run.run_number}`));
      container.appendChild(item);
    }
  }
}

function renderAlerts(notifs) {
  const container = document.getElementById("tab-alerts");
  container.replaceChildren();
  const unread = notifs.filter((n) => !n.is_read);
  if (unread.length > 0) {
    const markAll = el("button", "btn", `Mark all ${unread.length} read`);
    markAll.addEventListener("click", async () => {
      await apiPost("/api/notifications/read-all");
      chrome.runtime.sendMessage({ type: "REFRESH_BADGE" });
      await initPopup();
    });
    container.appendChild(markAll);
  }
  if (notifs.length === 0) {
    container.appendChild(el("div", "empty-desc", "No notifications yet."));
    return;
  }
  for (const n of notifs.slice(0, 15)) {
    const item = el("div", "list-item");
    item.appendChild(el("div", "item-title", n.title));
    if (n.message) item.appendChild(el("div", "metric-label", n.message));
    const meta = el("div", "item-meta");
    meta.appendChild(el("span", n.is_read ? "badge" : "badge accent", n.is_read ? "Read" : "Unread"));
    if (!n.is_read) {
      const readBtn = el("button", "link-btn", "Mark read");
      readBtn.addEventListener("click", async () => {
        await apiPost(`/api/notifications/${encodeURIComponent(n.id)}/read`);
        chrome.runtime.sendMessage({ type: "REFRESH_BADGE" });
        await initPopup();
      });
      meta.appendChild(readBtn);
    }
    item.appendChild(meta);
    container.appendChild(item);
  }
}

async function initPopup() {
  await loadSettings();
  const subtitle = document.getElementById("user-subtitle");
  const authEmpty = document.getElementById("auth-empty");
  const mainContent = document.getElementById("main-content");
  const banner = document.getElementById("repo-context-banner");

  try {
    const me = await apiGet("/api/auth/me");
    if (!me.authenticated) {
      subtitle.textContent = "Not connected";
      authEmpty.classList.remove("hidden");
      mainContent.classList.add("hidden");
      return;
    }

    subtitle.textContent = `@${me.user.github_username} · ${me.sync_status?.state || "ready"}`;
    authEmpty.classList.add("hidden");
    mainContent.classList.remove("hidden");

    const [activeRepoFullName, overview, commitsPage, prs, runs, notifs, repos] = await Promise.all([
      detectActiveGitHubRepo(),
      apiGet("/api/dashboard/overview"),
      apiGet("/api/commits?page=1&page_size=12"),
      apiGet("/api/pull-requests?filter_by=open"),
      apiGet("/api/actions/runs"),
      apiGet("/api/notifications"),
      apiGet("/api/repositories"),
    ]);

    if (activeRepoFullName) {
      const matched = repos.find((r) => r.full_name.toLowerCase() === activeRepoFullName.toLowerCase());
      if (matched) {
        banner.textContent = `Viewing ${matched.full_name} · ${matched.open_prs_count} open PRs · ${matched.open_issues_count} issues`;
        banner.classList.remove("hidden");
      } else {
        banner.classList.add("hidden");
      }
    }

    renderOverview(overview);
    renderCommits(commitsPage);
    renderPRsAndCI(prs, runs);
    renderAlerts(notifs);
  } catch {
    subtitle.textContent = "Backend unreachable";
    authEmpty.classList.remove("hidden");
    mainContent.classList.add("hidden");
  }
}

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-body").forEach((s) => s.classList.add("hidden"));
    btn.classList.add("active");
    document.getElementById(`tab-${btn.dataset.tab}`).classList.remove("hidden");
  });
});

document.getElementById("btn-open-app").addEventListener("click", () => {
  chrome.tabs.create({ url: appUrl });
});

document.getElementById("btn-connect-dashboard").addEventListener("click", () => {
  chrome.tabs.create({ url: appUrl });
});

document.getElementById("btn-sync").addEventListener("click", async () => {
  try {
    await apiPost("/api/sync/trigger?incremental=true");
    document.getElementById("user-subtitle").textContent = "Sync started...";
  } catch {
    // ignore
  }
});

document.getElementById("btn-settings").addEventListener("click", () => {
  document.getElementById("settings-panel").classList.toggle("hidden");
});

document.getElementById("btn-close-settings").addEventListener("click", () => {
  document.getElementById("settings-panel").classList.add("hidden");
});

document.getElementById("btn-save-settings").addEventListener("click", async () => {
  const newApi = document.getElementById("input-api-url").value.trim() || DEFAULT_API_URL;
  const newApp = document.getElementById("input-app-url").value.trim() || DEFAULT_APP_URL;
  await chrome.storage.sync.set({ apiUrl: newApi, appUrl: newApp });
  document.getElementById("settings-panel").classList.add("hidden");
  await initPopup();
});

initPopup();
