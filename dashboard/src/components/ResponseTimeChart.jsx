import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";

function fmt(iso) {
  return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

const TOOLTIP_STYLE = {
  background: "#13151f",
  border: "1px solid #1e2130",
  borderRadius: "6px",
  color: "#e2e8f0",
  fontSize: "12px",
};

function rangeLabel(m) {
  if (m < 60) return `${m}m`;
  if (m < 1440) return `${m / 60}h`;
  return `${m / 1440}d`;
}

export default function ResponseTimeChart({ data, minutes = 1440 }) {
  const formatted = data.map((d) => ({ ...d, time: fmt(d.time) }));

  return (
    <div className="card">
      <div className="card-header">
        <h3>Response Time (ms)</h3>
        <span className="badge">Last {rangeLabel(minutes)}</span>
      </div>
      {formatted.length === 0 ? (
        <div className="chart-empty">No response time data yet</div>
      ) : (
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={formatted} margin={{ top: 4, right: 8, left: -20, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e2130" vertical={false} />
            <XAxis
              dataKey="time"
              tick={{ fill: "#475569", fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              tick={{ fill: "#475569", fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              contentStyle={TOOLTIP_STYLE}
              cursor={{ fill: "rgba(255,255,255,0.03)" }}
              formatter={(v) => [`${v} ms`]}
            />
            <Legend
              wrapperStyle={{ fontSize: "12px", color: "#64748b", paddingTop: "8px" }}
            />
            <Bar
              dataKey="avg_ms"
              fill="#7c5cfc"
              radius={[3, 3, 0, 0]}
              maxBarSize={32}
              name="Avg (ms)"
            />
            <Bar
              dataKey="p95_ms"
              fill="#22d3a0"
              radius={[3, 3, 0, 0]}
              maxBarSize={32}
              name="P95 (ms)"
            />
          </BarChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
