const SEVERITY_COLORS = {
  CRITICAL: { bg: "rgba(255,107,53,0.15)", text: "#ff6b35" },
  HIGH:     { bg: "rgba(244,63,94,0.15)",  text: "#f43f5e" },
  MEDIUM:   { bg: "rgba(245,158,11,0.15)", text: "#f59e0b" },
  LOW:      { bg: "rgba(56,189,248,0.15)", text: "#38bdf8" },
  INFO:     { bg: "rgba(100,116,139,0.15)",text: "#64748b" },
};

const STATUS_COLORS = {
  OPEN:         { bg: "rgba(244,63,94,0.15)",  text: "#f43f5e" },
  ACKNOWLEDGED: { bg: "rgba(245,158,11,0.15)", text: "#f59e0b" },
  RESOLVED:     { bg: "rgba(34,211,160,0.15)", text: "#22d3a0" },
};

function ColorBadge({ value, map }) {
  const colors = map[value] ?? { bg: "rgba(100,116,139,0.15)", text: "#64748b" };
  return (
    <span className="level-badge" style={{ background: colors.bg, color: colors.text }}>
      {value}
    </span>
  );
}

export default function AlertsTable({ alerts }) {
  return (
    <div className="card full-width">
      <div className="card-header">
        <h3>Alerts</h3>
        <span className="badge">{alerts.length} total</span>
      </div>
      <div className="table-wrapper" style={{ maxHeight: "none" }}>
        <table className="log-table">
          <thead>
            <tr>
              <th>Time</th>
              <th>Name</th>
              <th>Severity</th>
              <th>Summary</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {alerts.length === 0 && (
              <tr>
                <td colSpan={5} className="empty">No alerts — system is healthy</td>
              </tr>
            )}
            {alerts.map((a) => (
              <tr key={a.id}>
                <td className="mono">
                  {new Date(a.created_at).toLocaleString()}
                </td>
                <td style={{ color: "#e2e8f0" }}>{a.alert_name}</td>
                <td>
                  <ColorBadge value={a.severity} map={SEVERITY_COLORS} />
                </td>
                <td className="truncate">{a.summary}</td>
                <td>
                  <ColorBadge value={a.status} map={STATUS_COLORS} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
