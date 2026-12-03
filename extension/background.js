const DEFAULT_API_URL = "http://127.0.0.1:8000";

async function getApiUrl() {
  const data = await chrome.storage.sync.get({ apiUrl: DEFAULT_API_URL });
  return (data.apiUrl || DEFAULT_API_URL).replace(/\/+$/, "");
}

async function refreshNotificationBadge() {
  try {
    const apiUrl = await getApiUrl();
    const res = await fetch(`${apiUrl}/api/notifications`, {
      credentials: "include",
    });
    if (!res.ok) {
      chrome.action.setBadgeText({ text: "" });
      return;
    }
    const items = await res.json();
    const unread = Array.isArray(items) ? items.filter((n) => !n.is_read).length : 0;
    chrome.action.setBadgeText({ text: unread > 0 ? String(unread) : "" });
    chrome.action.setBadgeBackgroundColor({ color: "#8B5CF6" });
  } catch {
    chrome.action.setBadgeText({ text: "" });
  }
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.alarms.create("gitpulse_poll", { periodInMinutes: 1 });
  refreshNotificationBadge();
});

chrome.runtime.onStartup.addListener(() => {
  chrome.alarms.create("gitpulse_poll", { periodInMinutes: 1 });
  refreshNotificationBadge();
});

chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === "gitpulse_poll") {
    refreshNotificationBadge();
  }
});

chrome.runtime.onMessage.addListener((msg) => {
  if (msg && msg.type === "REFRESH_BADGE") {
    refreshNotificationBadge();
  }
});
