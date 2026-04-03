import {
  AreaChart,
  Area,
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

export default function TrafficChart({ data, minutes = 1440 }) {
  const formatted = data.map((d) => ({ ...d, time: fmt(d.time) }));

  return (
    <div className="card">
      <div className="card-header">
        <h3>Traffic Overview</h3>
        <span className="badge">Last {rangeLabel(minutes)}</span>
      </div>
      {formatted.length === 0 ? (
        <div className="chart-empty">No traffic data yet</div>
      ) : (
        <ResponsiveContainer width="100%" height={200}>
          <AreaChart data={formatted} margin={{ top: 4, right: 8, left: -20, bottom: 0 }}>
            <defs>
              <linearGradient id="gReq" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#7c5cfc" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#7c5cfc" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="gErr" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#f43f5e" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#f43f5e" stopOpacity={0} />
              </linearGradient>
            </defs>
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
            <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ stroke: "#1e2130" }} />
            <Legend
              wrapperStyle={{ fontSize: "12px", color: "#64748b", paddingTop: "8px" }}
            />
            <Area
              type="monotone"
              dataKey="requests"
              stroke="#7c5cfc"
              fill="url(#gReq)"
              strokeWidth={2}
              dot={false}
              name="Requests"
            />
            <Area
              type="monotone"
              dataKey="errors"
              stroke="#f43f5e"
              fill="url(#gErr)"
              strokeWidth={2}
              dot={false}
              name="Errors"
            />
          </AreaChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
