function KpiCard({ title, value, delta, deltaType, subtitle }) {
  return (
    <div className="kpi-card">
      <div className="kpi-title">{title}</div>
      <div className="kpi-value-row">
        <span className="kpi-value">{value}</span>
        {delta != null && (
          <span className={`kpi-delta ${deltaType}`}>{delta}</span>
        )}
      </div>
      {subtitle && <div className="kpi-subtitle">{subtitle}</div>}
    </div>
  );
}

export default function KpiCards({ metrics, logCounts }) {
  const total =
    (logCounts.INFO ?? 0) +
    (logCounts.WARN ?? 0) +
    (logCounts.ERROR ?? 0) +
    (logCounts.CRITICAL ?? 0);
  const errorCount = (logCounts.ERROR ?? 0) + (logCounts.CRITICAL ?? 0);
  const uptime =
    total > 0 ? (((total - errorCount) / total) * 100).toFixed(2) : "100.00";

  const errorRate = ((metrics.error_rate ?? 0) * 100).toFixed(2);
  const p95 = Math.round(metrics.p95_latency ?? 0);
  const requests = Math.round(metrics.request_count ?? 0).toLocaleString();

  const errorHigh = parseFloat(errorRate) > 5;

  return (
    <div className="kpi-row">
      <KpiCard
        title="Uptime"
        value={`${uptime}%`}
        delta="Last 60 min"
        deltaType="up"
        subtitle="Based on log success rate"
      />
      <KpiCard
        title="Response Time"
        value={`${p95} ms`}
        delta="P95"
        deltaType="neutral"
        subtitle="Last agent cycle"
      />
      <KpiCard
        title="Error Rate"
        value={`${errorRate}%`}
        delta={errorHigh ? "▲ High" : "▼ Normal"}
        deltaType={errorHigh ? "down" : "up"}
        subtitle="Last agent cycle"
      />
      <KpiCard
        title="Total Requests"
        value={requests}
        delta={requests !== "0" ? "Active" : "No data"}
        deltaType="neutral"
        subtitle="Last agent cycle"
      />
    </div>
  );
}
