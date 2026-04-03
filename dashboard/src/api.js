const API_BASE = "http://localhost:8001";

export async function fetchAlerts() {
  const res = await fetch(`${API_BASE}/api/dashboard/alerts`);
  return res.json();
}

export async function fetchMetrics() {
  const res = await fetch(`${API_BASE}/api/dashboard/metrics`);
  return res.json();
}

export async function fetchLogSummary() {
  const res = await fetch(`${API_BASE}/api/dashboard/log-summary`);
  return res.json();
}
