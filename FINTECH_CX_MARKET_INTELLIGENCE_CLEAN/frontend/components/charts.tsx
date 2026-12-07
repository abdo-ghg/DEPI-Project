type SparkProps = {
  series: number[];
  width?: number;
  height?: number;
  stroke?: string;
  showLast?: boolean;
};

export function Sparkline({
  series,
  width = 64,
  height = 20,
  stroke = "#8966BD",
  showLast = true,
}: SparkProps) {
  const min = Math.min(...series);
  const max = Math.max(...series);
  const span = max - min || 1;
  const step = width / Math.max(series.length - 1, 1);
  const pts = series.map((v, i) => {
    const x = i * step;
    const y = height - 2 - ((v - min) / span) * (height - 4);
    return [x, y] as const;
  });
  const d = pts.map(([x, y], i) => `${i === 0 ? "M" : "L"}${x.toFixed(1)} ${y.toFixed(1)}`).join(" ");
  const last = pts[pts.length - 1];

  return (
    <svg width={width} height={height} fill="none" aria-hidden="true">
      <path d={d} stroke={stroke} strokeWidth="1.3" strokeLinecap="round" strokeLinejoin="round" />
      {showLast ? <circle cx={last[0]} cy={last[1]} r="1.9" fill={stroke} /> : null}
    </svg>
  );
}

const sData = [
  { label: "12 Oct", value: 0.42 },
  { label: "19 Oct", value: 0.45 },
  { label: "26 Oct", value: 0.39 },
  { label: "02 Nov", value: 0.47 },
  { label: "09 Nov", value: 0.44 },
  { label: "16 Nov", value: 0.52 },
  { label: "23 Nov", value: 0.5 },
  { label: "30 Nov", value: 0.57 },
  { label: "07 Dec", value: 0.61 },
];

export function SentimentChart({ width = 660, height = 176 }: { width?: number; height?: number }) {
  const padL = 34;
  const padB = 24;
  const plotW = width - padL - 16;
  const plotH = height - padB - 10;
  const lo = 0.3;
  const hi = 0.7;
  const x = (i: number) => padL + (i * plotW) / (sData.length - 1);
  const y = (v: number) => 10 + plotH - ((v - lo) / (hi - lo)) * plotH;

  const line = sData.map((d, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)} ${y(d.value).toFixed(1)}`).join(" ");
  const area = `${line} L${x(sData.length - 1).toFixed(1)} ${(10 + plotH).toFixed(1)} L${padL} ${(10 + plotH).toFixed(1)} Z`;
  const gridVals = [0.7, 0.5, 0.3];

  return (
    <svg width={width} height={height} fill="none" aria-hidden="true">
      {gridVals.map((g) => (
        <g key={g}>
          <line
            x1={padL}
            x2={width - 16}
            y1={y(g)}
            y2={y(g)}
            stroke="#E4DDC8"
            strokeWidth="1"
            strokeDasharray={g === 0.5 ? "3 4" : undefined}
          />
          <text x={0} y={y(g) + 3.5} fill="#8B8A83" fontSize="10.5" fontFamily="General Sans">
            {g.toFixed(1)}
          </text>
        </g>
      ))}
      <path d={area} fill="#8966BD" opacity="0.07" />
      <path d={line} stroke="#8966BD" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      {sData.map((d, i) => (
        <g key={d.label}>
          <circle cx={x(i)} cy={y(d.value)} r="3" fill="#FCF8ED" stroke="#8966BD" strokeWidth="1.6" />
          <text
            x={x(i)}
            y={height - 6}
            fill="#8B8A83"
            fontSize="10.5"
            textAnchor={i === 0 ? "start" : i === sData.length - 1 ? "end" : "middle"}
            fontFamily="General Sans"
          >
            {d.label}
          </text>
        </g>
      ))}
      <circle cx={x(sData.length - 1)} cy={y(0.61)} r="4.6" fill="#FFBC1A" stroke="#2C2C2C" strokeWidth="1.4" />
      <text
        x={x(sData.length - 1) - 12}
        y={y(0.61) - 12}
        fill="#2C2C2C"
        fontSize="11.5"
        fontWeight="600"
        textAnchor="end"
        fontFamily="General Sans"
      >
        0.61
      </text>
    </svg>
  );
}

export function StepChart({
  series,
  width = 300,
  height = 96,
}: {
  series: { label: string; value: number }[];
  width?: number;
  height?: number;
}) {
  const padB = 18;
  const plotH = height - padB - 8;
  const lo = Math.min(...series.map((s) => s.value)) - 0.6;
  const hi = Math.max(...series.map((s) => s.value)) + 0.3;
  const step = width / series.length;
  const y = (v: number) => 8 + plotH - ((v - lo) / (hi - lo)) * plotH;

  let d = "";
  series.forEach((s, i) => {
    const x0 = i * step + step / 2;
    if (i === 0) d += `M${x0.toFixed(1)} ${y(s.value).toFixed(1)}`;
    else d += ` H${x0.toFixed(1)} V${y(s.value).toFixed(1)}`;
    if (i < series.length - 1) d += ` H${(x0 + step).toFixed(1)}`;
  });

  return (
    <svg width={width} height={height} fill="none" aria-hidden="true">
      <path d={d} stroke="#2C2C2C" strokeWidth="1.6" strokeLinecap="square" strokeLinejoin="miter" />
      {series.map((s, i) => (
        <g key={s.label}>
          <circle cx={i * step + step / 2} cy={y(s.value)} r="2.6" fill="#FFBC1A" stroke="#2C2C2C" strokeWidth="1.2" />
          <text
            x={i * step + step / 2}
            y={height - 4}
            fill="#8B8A83"
            fontSize="10"
            textAnchor="middle"
            fontFamily="General Sans"
          >
            {s.label}
          </text>
        </g>
      ))}
    </svg>
  );
}

export function Bars({ values, color = "#8966BD" }: { values: number[]; color?: string }) {
  const max = Math.max(...values);
  return (
    <div className="flex h-8 items-end gap-[3px]">
      {values.map((v, i) => (
        <span
          key={i}
          style={{ height: `${Math.max(8, (v / max) * 100)}%`, backgroundColor: color }}
          className="w-[6px]"
        />
      ))}
    </div>
  );
}

/* ---------------- dashboard charts ---------------- */

export function AreaChart({
  data,
  width = 660,
  height = 190,
  color = "#8966BD",
}: {
  data: { label: string; value: number }[];
  width?: number;
  height?: number;
  color?: string;
}) {
  if (!data.length) {
    return (
      <svg width={width} height={height} fill="none" aria-hidden="true">
        <text x={width / 2} y={height / 2} fill="#8B8A83" fontSize="11" textAnchor="middle" fontFamily="General Sans">
          No monthly data yet
        </text>
      </svg>
    );
  }
  const padL = 38;
  const padB = 22;
  const plotW = width - padL - 12;
  const plotH = height - padB - 12;
  const values = data.map((d) => d.value).filter((v) => Number.isFinite(v));
  const max = values.length ? Math.max(...values) * 1.1 : 1;
  const x = (i: number) => padL + (i * plotW) / Math.max(data.length - 1, 1);
  const y = (v: number) => 12 + plotH - (v / max) * plotH;
  const line = data.map((d, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)} ${y(d.value).toFixed(1)}`).join(" ");
  const area = `${line} L${x(data.length - 1).toFixed(1)} ${12 + plotH} L${padL} ${12 + plotH} Z`;

  return (
    <svg width={width} height={height} fill="none" aria-hidden="true">
      {[0, 0.5, 1].map((f) => (
        <g key={f}>
          <line
            x1={padL}
            x2={width - 12}
            y1={12 + plotH * (1 - f)}
            y2={12 + plotH * (1 - f)}
            stroke="#E4DDC8"
            strokeDasharray={f === 0 ? undefined : "3 4"}
          />
          <text x={0} y={12 + plotH * (1 - f) + 3.5} fill="#8B8A83" fontSize="10" fontFamily="General Sans">
            {Math.round(max * f)}
          </text>
        </g>
      ))}
      <path d={area} fill={color} opacity="0.08" />
      <path d={line} stroke={color} strokeWidth="1.8" strokeLinejoin="round" strokeLinecap="round" />
      {data.map((d, i) =>
        i === data.length - 1 ? (
          <circle key={d.label} cx={x(i)} cy={y(d.value)} r="3.4" fill="#FFBC1A" stroke="#2C2C2C" strokeWidth="1.2" />
        ) : (
          <circle key={d.label} cx={x(i)} cy={y(d.value)} r="2" fill="#FCF8ED" stroke={color} strokeWidth="1.3" />
        ),
      )}
      {data.map((d, i) => (
        <text
          key={d.label}
          x={x(i)}
          y={height - 4}
          fill="#8B8A83"
          fontSize="10"
          textAnchor={i === 0 ? "start" : i === data.length - 1 ? "end" : "middle"}
          fontFamily="General Sans"
        >
          {i % 2 === 0 || i === data.length - 1 ? d.label : ""}
        </text>
      ))}
    </svg>
  );
}

export function ProfitChart({
  data,
  width = 640,
  height = 210,
}: {
  data: { month: string; profit: number; target: number; forecast?: boolean }[];
  width?: number;
  height?: number;
}) {
  if (!data.length) {
    return (
      <svg width={width} height={height} fill="none" aria-hidden="true">
        <text x={width / 2} y={height / 2} fill="#8B8A83" fontSize="11" textAnchor="middle" fontFamily="General Sans">
          No profit series yet
        </text>
      </svg>
    );
  }
  const padL = 40;
  const padB = 22;
  const plotW = width - padL - 10;
  const plotH = height - padB - 14;
  const max = Math.max(...data.map((d) => Math.max(d.profit, d.target)), 1) * 1.12;
  const slot = plotW / data.length;
  const barW = Math.min(13, slot * 0.3);
  const y = (v: number) => 14 + plotH - (v / max) * plotH;
  const forecast = data.filter((d) => d.forecast);

  return (
    <svg width={width} height={height} fill="none" aria-hidden="true">
      {[0, 0.25, 0.5, 0.75, 1].map((f) => (
        <g key={f}>
          <line x1={padL} x2={width - 10} y1={14 + plotH * (1 - f)} y2={14 + plotH * (1 - f)} stroke="#EDE8DB" />
          <text x={0} y={14 + plotH * (1 - f) + 3.5} fill="#8B8A83" fontSize="10" fontFamily="General Sans">
            {Math.round((max * f) / 10) * 10}
          </text>
        </g>
      ))}
      {data.map((d, i) => {
        const cx = padL + slot * i + slot / 2;
        return (
          <g key={d.month}>
            <rect x={cx - barW - 1.5} y={y(d.profit)} width={barW} height={Math.max(1, 14 + plotH - y(d.profit))} fill={d.forecast ? "#C9B8E0" : "#8966BD"} />
            <rect x={cx + 1.5} y={y(d.target)} width={barW} height={Math.max(1, 14 + plotH - y(d.target))} fill="#E7DEC5" />
            <text x={cx} y={height - 4} fill="#8B8A83" fontSize="10" textAnchor="middle" fontFamily="General Sans">
              {d.month}
            </text>
          </g>
        );
      })}
      {forecast.length > 1 ? (
        <path
          d={forecast
            .map((d, i) => {
              const idx = data.indexOf(d);
              const cx = padL + slot * idx + slot / 2;
              return `${i === 0 ? "M" : "L"}${cx.toFixed(1)} ${y(d.profit).toFixed(1)}`;
            })
            .join(" ")}
          stroke="#2C2C2C"
          strokeWidth="1.4"
          strokeDasharray="4 3"
        />
      ) : null}
    </svg>
  );
}

const DONUT = ["#8966BD", "#FFBC1A", "#FF562B", "#2C2C2C", "#B9B3A2"];

export function Donut({ data, size = 132 }: { data: { name: string; value: number }[]; size?: number }) {
  const total = data.reduce((s, d) => s + (Number.isFinite(d.value) ? d.value : 0), 0) || 1;
  const r = size / 2 - 12;
  const c = 2 * Math.PI * r;
  let acc = 0;

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden="true">
      <g transform={`rotate(-90 ${size / 2} ${size / 2})`}>
        {data.map((d, i) => {
          const len = (d.value / total) * c;
          const dash = `${len} ${c - len}`;
          const offset = -acc;
          acc += len;
          return (
            <circle
              key={d.name}
              cx={size / 2}
              cy={size / 2}
              r={r}
              fill="none"
              stroke={DONUT[i % DONUT.length]}
              strokeWidth="16"
              strokeDasharray={dash}
              strokeDashoffset={offset}
            />
          );
        })}
      </g>
    </svg>
  );
}

export function HBars({
  data,
  tone = "purple",
  format = (v: number) => String(v),
}: {
  data: { label: string; value: number }[];
  tone?: "purple" | "flame" | "yellow";
  format?: (v: number) => string;
}) {
  const max = Math.max(...data.map((d) => (Number.isFinite(d.value) ? d.value : 0)), 1);
  const bg = tone === "flame" ? "bg-flame" : tone === "yellow" ? "bg-yellow" : "bg-purple";
  return (
    <div className="space-y-3">
      {data.map((d) => (
        <div key={d.label}>
          <div className="flex items-baseline justify-between">
            <span className="text-[12px] text-graphite">{d.label}</span>
            <span className="num text-[12px]">{format(d.value)}</span>
          </div>
          <div className="mt-1.5 h-[5px] w-full bg-biscuit">
            <div className={`h-full ${bg}`} style={{ width: `${(Math.max(d.value, 0) / max) * 100}%` }} />
          </div>
        </div>
      ))}
    </div>
  );
}

export function CompetitorBars({
  rows,
  ours,
  width = 640,
  height = 220,
}: {
  rows: { provider: string; rate: number }[];
  ours?: number;
  width?: number;
  height?: number;
}) {
  const padL = 12;
  const padB = 26;
  const plotH = height - padB - 16;
  const max = Math.max(...rows.map((r) => r.rate), ours ?? 0, 1) * 1.25;
  const slot = (width - padL * 2) / Math.max(rows.length, 1);
  const barW = Math.min(46, slot * 0.52);
  const y = (v: number) => 16 + plotH - (v / max) * plotH;

  return (
    <svg width={width} height={height} fill="none" aria-hidden="true">
      <line x1={padL} x2={width - padL} y1={16 + plotH} y2={16 + plotH} stroke="#2C2C2C" strokeWidth="1" />
      {rows.map((r, i) => {
        const cx = padL + slot * i + slot / 2;
        return (
          <g key={r.provider}>
            <rect x={cx - barW / 2} y={y(r.rate)} width={barW} height={Math.max(1, 16 + plotH - y(r.rate))} fill={i % 2 === 0 ? "#8966BD" : "#C9B8E0"} />
            <text x={cx} y={y(r.rate) - 6} fill="#2C2C2C" fontSize="11" textAnchor="middle" fontFamily="General Sans" fontWeight="600">
              {Number.isFinite(r.rate) ? `${r.rate}%` : "–"}
            </text>
            <text x={cx} y={height - 8} fill="#73726C" fontSize="10" textAnchor="middle" fontFamily="General Sans">
              {r.provider}
            </text>
          </g>
        );
      })}
      {Number.isFinite(ours ?? NaN) ? (
        <g>
          <line x1={padL} x2={width - padL} y1={y(ours as number)} y2={y(ours as number)} stroke="#FFBC1A" strokeWidth="1.6" strokeDasharray="5 4" />
          <text x={width - padL} y={10} fill="#2C2C2C" fontSize="10" textAnchor="end" fontFamily="General Sans">
            ours {(ours as number).toFixed(2)}% (dashed)
          </text>
        </g>
      ) : null}
    </svg>
  );
}

export function CityMap({
  cities,
  width = 340,
  height = 320,
}: {
  cities: { name: string; volume: number; x: number; y: number }[];
  width?: number;
  height?: number;
}) {
  const max = Math.max(...cities.map((c) => c.volume), 1);
  const px = (x: number) => 20 + x * (width - 60);
  const py = (y: number) => 24 + y * (height - 60);
  const outline =
    "M60 40 L182 32 L206 52 L196 84 L186 92 L172 150 L196 190 L182 232 L166 282 L84 282 L60 40 Z";

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} fill="none" aria-hidden="true">
      <path d={outline} fill="#F6F2E7" stroke="#E4DDC8" strokeWidth="1.4" />
      {cities.map((c) => {
        const r = 3 + (c.volume / max) * 8;
        return (
          <g key={c.name}>
            <circle cx={px(c.x)} cy={py(c.y)} r={r} fill="#8966BD" opacity="0.22" />
            <circle cx={px(c.x)} cy={py(c.y)} r={2.4} fill="#6B4C9A" />
            <text x={px(c.x) + r + 4} y={py(c.y) + 3.5} fill="#3C3C3B" fontSize="9.5" fontFamily="General Sans">
              {c.name}
            </text>
          </g>
        );
      })}
      <text x={12} y={height - 8} fill="#8B8A83" fontSize="9" fontFamily="General Sans">
        schematic · dot size = ticket volume
      </text>
    </svg>
  );
}
