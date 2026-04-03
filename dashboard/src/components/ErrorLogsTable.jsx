const LEVEL_COLORS = {
  CRITICAL: { bg: "rgba(255,107,53,0.15)", text: "#ff6b35" },
  ERROR:    { bg: "rgba(244,63,94,0.15)",  text: "#f43f5e" },
};

function LevelBadge({ level }) {
  const colors = LEVEL_COLORS[level] ?? { bg: "rgba(100,116,139,0.15)", text: "#64748b" };
  return (
    <span
      className="level-badge"
      style={{ background: colors.bg, color: colors.text }}
    >
      {level}
    </span>
  );
}

function rangeLabel(m) {
  if (m < 60) return `${m}m`;
  if (m < 1440) return `${m / 60}h`;
  return `${m / 1440}d`;
}

export default function ErrorLogsTable({ logs, minutes = 1440 }) {
  return (
    <div className="card">
      <div className="card-header">
        <h3>Error Logs</h3>
        <span className="badge">Last {rangeLabel(minutes)}</span>
      </div>
      <div className="table-wrapper">
        <table className="log-table">
          <thead>
            <tr>
              <th>Time</th>
              <th>Type</th>
              <th>Message</th>
              <th>Path</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {logs.length === 0 && (
              <tr>
                <td colSpan={5} className="empty">No recent errors</td>
              </tr>
            )}
            {logs.map((log) => (
              <tr key={log.id}>
                <td className="mono">
                  {new Date(log.timestamp).toLocaleTimeString()}
                </td>
                <td>
                  <LevelBadge level={log.level} />
                </td>
                <td className="truncate">{log.message}</td>
                <td className="mono">{log.endpoint}</td>
                <td className="mono">{log.status_code}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
