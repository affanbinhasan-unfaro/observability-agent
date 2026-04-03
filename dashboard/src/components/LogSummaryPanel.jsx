const LEVEL_COLORS = {
  INFO:     { bg: "#dbeafe", text: "#1e40af" },
  WARN:     { bg: "#fef9c3", text: "#854d0e" },
  ERROR:    { bg: "#ffedd5", text: "#9a3412" },
  CRITICAL: { bg: "#fee2e2", text: "#991b1b" },
};

export default function LogSummaryPanel({ logCounts }) {
  return (
    <div className="panel">
      <h2>Log Summary <span className="subtitle">(last 60 min)</span></h2>
      <div className="log-badges">
        {Object.entries(LEVEL_COLORS).map(([level, colors]) => (
          <div key={level} className="log-badge" style={{ background: colors.bg, color: colors.text }}>
            <span className="log-count">{logCounts[level] ?? 0}</span>
            <span className="log-level">{level}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
