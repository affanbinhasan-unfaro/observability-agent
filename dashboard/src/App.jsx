import { useEffect, useState } from "react";
import { fetchAlerts, fetchLogSummary, fetchMetrics } from "./api";
import AlertsPanel from "./components/AlertsPanel";
import LogSummaryPanel from "./components/LogSummaryPanel";
import MetricsPanel from "./components/MetricsPanel";
import "./App.css";

export default function App() {
  const [alerts, setAlerts] = useState([]);
  const [metrics, setMetrics] = useState({});
  const [logCounts, setLogCounts] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [refreshedAt, setRefreshedAt] = useState(null);

  useEffect(() => {
    async function loadAll() {
      setLoading(true);
      setError(null);
      try {
        const [alertsData, metricsData, logData] = await Promise.all([
          fetchAlerts(),
          fetchMetrics(),
          fetchLogSummary(),
        ]);
        setAlerts(alertsData.alerts ?? []);
        setMetrics(metricsData.metrics ?? {});
        setLogCounts(logData.log_counts ?? {});
        setRefreshedAt(new Date());
      } catch (err) {
        setError("Failed to load data. Is the dashboard API running on port 8001?");
      } finally {
        setLoading(false);
      }
    }

    loadAll();
    const interval = setInterval(loadAll, 60_000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="app">
      <header>
        <h1>Observability Dashboard</h1>
        {refreshedAt && (
          <span className="refresh-time">
            Last refreshed: {refreshedAt.toLocaleTimeString()} · auto-refreshes every 60s
          </span>
        )}
      </header>

      {loading && <div className="loading">Loading...</div>}
      {error && <div className="error">{error}</div>}

      {!loading && !error && (
        <main>
          <LogSummaryPanel logCounts={logCounts} />
          <MetricsPanel metrics={metrics} />
          <AlertsPanel alerts={alerts} />
        </main>
      )}
    </div>
  );
}
