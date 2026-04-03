import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from "recharts";

const LEVELS = [
  { key: "INFO",     color: "#38bdf8" },
  { key: "WARN",     color: "#f59e0b" },
  { key: "ERROR",    color: "#f43f5e" },
  { key: "CRITICAL", color: "#ff6b35" },
];

function DonutChart({ label, count, total, color }) {
  const filled = total > 0 ? count : 0;
  const rest   = total > 0 ? Math.max(0, total - count) : 1;
  const data   = [
    { name: label, value: filled },
    { name: "rest",  value: rest },
  ];

  return (
    <div className="donut-item">
      <ResponsiveContainer width="100%" height={90}>
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            innerRadius={28}
            outerRadius={38}
            startAngle={90}
            endAngle={-270}
            dataKey="value"
            stroke="none"
          >
            <Cell fill={filled > 0 ? color : "#1e2130"} />
            <Cell fill="#1a1c28" />
          </Pie>
          <Tooltip
            contentStyle={{
              background: "#13151f",
              border: "1px solid #1e2130",
              borderRadius: "6px",
              color: "#e2e8f0",
              fontSize: "12px",
            }}
            formatter={(v, n) => (n !== "rest" ? [v.toLocaleString(), label] : null)}
          />
        </PieChart>
      </ResponsiveContainer>
      <div className="donut-label">
        <span className="donut-count" style={{ color }}>
          {count.toLocaleString()}
        </span>
        <span className="donut-name">{label}</span>
      </div>
    </div>
  );
}

function rangeLabel(m) {
  if (m < 60) return `${m}m`;
  if (m < 1440) return `${m / 60}h`;
  return `${m / 1440}d`;
}

export default function LogDistributionCharts({ logCounts, minutes = 1440 }) {
  const total = LEVELS.reduce((sum, { key }) => sum + (logCounts[key] ?? 0), 0);

  return (
    <div className="card">
      <div className="card-header">
        <h3>Log Distribution</h3>
        <span className="badge">Last {rangeLabel(minutes)}</span>
      </div>
      <div className="donut-grid">
        {LEVELS.map(({ key, color }) => (
          <DonutChart
            key={key}
            label={key}
            count={logCounts[key] ?? 0}
            total={total}
            color={color}
          />
        ))}
      </div>
    </div>
  );
}
