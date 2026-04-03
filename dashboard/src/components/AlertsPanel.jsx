const SEVERITY_COLORS = {
  CRITICAL: { bg: "#fee2e2", text: "#991b1b", badge: "#dc2626" },
  HIGH:     { bg: "#ffedd5", text: "#9a3412", badge: "#ea580c" },
  MEDIUM:   { bg: "#fef9c3", text: "#854d0e", badge: "#ca8a04" },
  LOW:      { bg: "#dbeafe", text: "#1e40af", badge: "#2563eb" },
};

function SeverityBadge({ severity }) {
  const colors = SEVERITY_COLORS[severity] || SEVERITY_COLORS.LOW;
  return (
    <span style={{
      background: colors.badge,
      color: "#fff",
      padding: "2px 8px",
      borderRadius: 4,
      fontSize: 12,
      fontWeight: 700,
    }}>
      {severity}
    </span>
  );
}

export default function AlertsPanel({ alerts }) {
  return (
    <div className="panel">
      <h2>Alerts</h2>
      {alerts.length === 0 ? (
        <p className="empty">No alerts.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Severity</th>
              <th>Alert</th>
              <th>Summary</th>
              <th>Status</th>
              <th>Time</th>
            </tr>
          </thead>
          <tbody>
            {alerts.map((a) => (
              <tr key={a.id}>
                <td><SeverityBadge severity={a.severity} /></td>
                <td>{a.alert_name}</td>
                <td>{a.summary}</td>
                <td>
                  <span className={`status status-${a.status.toLowerCase()}`}>
                    {a.status}
                  </span>
                </td>
                <td>{new Date(a.created_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
