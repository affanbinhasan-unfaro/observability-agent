import { useCallback, useEffect, useState } from "react";
import {
  fetchAlerts,
  fetchLogSummary,
  fetchMetrics,
  fetchTraffic,
  fetchResponseTime,
  fetchRecentLogs,
} from "./api";
import KpiCards from "./components/KpiCards";
import TrafficChart from "./components/TrafficChart";
import ResponseTimeChart from "./components/ResponseTimeChart";
import ErrorLogsTable from "./components/ErrorLogsTable";
import LogDistributionCharts from "./components/LogDistributionCharts";
import AlertsTable from "./components/AlertsTable";
import TimeRangeSelector from "./components/TimeRangeSelector";
import "./App.css";

const TABS = ["Overview", "Alerts"];

export default function App() {
  const [activeTab, setActiveTab] = useState("Overview");
  const [minutes, setMinutes] = useState(1440);       // default: 24 h
  const [bucketMinutes, setBucketMinutes] = useState(60);
  const [data, setData] = useState({
    alerts: [],
    metrics: {},
    logCounts: {},
    traffic: [],
    responseTime: [],
    recentLogs: [],
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [refreshedAt, setRefreshedAt] = useState(null);

  const loadAll = useCallback(async () => {
    setError(null);
    try {
      const [alertsRes, metricsRes, logRes, trafficRes, rtRes, logsRes] =
        await Promise.all([
          fetchAlerts(),
          fetchMetrics(),
          fetchLogSummary(minutes),
          fetchTraffic(minutes, bucketMinutes),
          fetchResponseTime(minutes, bucketMinutes),
          fetchRecentLogs(minutes),
        ]);
      setData({
        alerts: alertsRes.alerts ?? [],
        metrics: metricsRes.metrics ?? {},
        logCounts: logRes.log_counts ?? {},
        traffic: trafficRes.traffic ?? [],
        responseTime: rtRes.response_time ?? [],
        recentLogs: logsRes.logs ?? [],
      });
      setRefreshedAt(new Date());
    } catch {
      setError("Failed to connect to dashboard API on port 8001");
    } finally {
      setLoading(false);
    }
  }, [minutes, bucketMinutes]);

  useEffect(() => {
    loadAll();
    const interval = setInterval(loadAll, 60_000);
    return () => clearInterval(interval);
  }, [loadAll]);

  function handleRangeChange(m, b) {
    setMinutes(m);
    setBucketMinutes(b);
  }

  return (
    <div className="dashboard">
      <header className="dash-header">
        <div className="dash-header-left">
          <span className="dash-logo">◉</span>
          <h1>Monitoring Dashboard</h1>
        </div>
        <div className="dash-header-right">
          {refreshedAt && (
            <span className="refresh-text">
              Updated {refreshedAt.toLocaleTimeString()} · auto-refresh every 60s
            </span>
          )}
          <button className="refresh-btn" onClick={loadAll}>
            ↻ Refresh
          </button>
        </div>
      </header>

      <nav className="dash-nav">
        {TABS.map((tab) => (
          <button
            key={tab}
            className={`nav-tab${activeTab === tab ? " active" : ""}`}
            onClick={() => setActiveTab(tab)}
          >
            {tab}
          </button>
        ))}
      </nav>

      {loading && !refreshedAt && (
        <div className="loading-state">
          <div className="loading-spinner" />
          Loading dashboard data…
        </div>
      )}
      {error && <div className="error-banner">{error}</div>}

      {!loading && !error && (
        <main className="dash-content">
          {activeTab === "Overview" && (
            <>
              <div className="content-toolbar">
                <span className="toolbar-label">Time range</span>
                <TimeRangeSelector minutes={minutes} onChange={handleRangeChange} />
              </div>
              <KpiCards metrics={data.metrics} logCounts={data.logCounts} />
              <div className="charts-row">
                <TrafficChart data={data.traffic} minutes={minutes} />
                <ResponseTimeChart data={data.responseTime} minutes={minutes} />
              </div>
              <div className="bottom-row">
                <ErrorLogsTable logs={data.recentLogs} minutes={minutes} />
                <LogDistributionCharts logCounts={data.logCounts} minutes={minutes} />
              </div>
            </>
          )}
          {activeTab === "Alerts" && (
            <AlertsTable alerts={data.alerts} />
          )}
        </main>
      )}
    </div>
  );
}
