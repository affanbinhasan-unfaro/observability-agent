export const TIME_RANGES = [
  { label: "5m",  minutes: 5,     bucketMinutes: 1  },
  { label: "10m", minutes: 10,    bucketMinutes: 2  },
  { label: "15m", minutes: 15,    bucketMinutes: 3  },
  { label: "30m", minutes: 30,    bucketMinutes: 5  },
  { label: "45m", minutes: 45,    bucketMinutes: 5  },
  { label: "1h",  minutes: 60,    bucketMinutes: 5  },
  { label: "6h",  minutes: 360,   bucketMinutes: 30 },
  { label: "24h", minutes: 1440,  bucketMinutes: 60 },
  { label: "7d",  minutes: 10080, bucketMinutes: 360 },
];

export default function TimeRangeSelector({ minutes, onChange }) {
  return (
    <div className="time-range-selector">
      {TIME_RANGES.map((r) => (
        <button
          key={r.label}
          className={`range-btn${minutes === r.minutes ? " active" : ""}`}
          onClick={() => onChange(r.minutes, r.bucketMinutes)}
        >
          {r.label}
        </button>
      ))}
    </div>
  );
}
