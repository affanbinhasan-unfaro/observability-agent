const API_BASE = "http://localhost:8001";

async function get(path) {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(`${res.status} ${path}`);
  return res.json();
}

export const fetchAlerts = () => get("/api/dashboard/alerts");
export const fetchMetrics = () => get("/api/dashboard/metrics");
export const fetchLogSummary = (minutes = 1440) =>
  get(`/api/dashboard/log-summary?minutes=${minutes}`);
export const fetchTraffic = (minutes = 1440, bucketMinutes = 60) =>
  get(`/api/dashboard/traffic?minutes=${minutes}&bucket_minutes=${bucketMinutes}`);
export const fetchResponseTime = (minutes = 1440, bucketMinutes = 60) =>
  get(`/api/dashboard/response-time?minutes=${minutes}&bucket_minutes=${bucketMinutes}`);
export const fetchRecentLogs = (minutes = 1440) =>
  get(`/api/dashboard/recent-logs?minutes=${minutes}`);
