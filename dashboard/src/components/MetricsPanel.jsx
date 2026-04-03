export default function MetricsPanel({ metrics }) {
  const errorPct = ((metrics.error_rate ?? 0) * 100).toFixed(1);
  const p95 = (metrics.p95_latency ?? 0).toFixed(0);
  const reqCount = metrics.request_count ?? 0;

  return (
    <div className="panel">
      <h2>Metrics</h2>
      <div className="metrics-grid">
        <div className="metric-card">
          <div className="metric-value" style={{ color: parseFloat(errorPct) > 10 ? "#dc2626" : "#16a34a" }}>
            {errorPct}%
          </div>
          <div className="metric-label">Error Rate</div>
        </div>
        <div className="metric-card">
          <div className="metric-value" style={{ color: parseFloat(p95) > 1000 ? "#ea580c" : "#2563eb" }}>
            {p95}ms
          </div>
          <div className="metric-label">P95 Latency</div>
        </div>
        <div className="metric-card">
          <div className="metric-value" style={{ color: "#6b7280" }}>
            {reqCount.toLocaleString()}
          </div>
          <div className="metric-label">Request Count</div>
        </div>
      </div>
    </div>
  );
}
