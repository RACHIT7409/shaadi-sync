import type { NewTable } from "../types";

/** Small live preview of a table layout while it is being edited. */
export function MiniHall({ tables }: { tables: NewTable[] }) {
  const cols = Math.min(8, Math.max(4, Math.ceil(Math.sqrt(tables.length * 1.6))));
  const rows = Math.ceil(tables.length / cols);
  const cell = 46, w = cols * cell, h = rows * cell + 26;
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="mini-hall" role="img"
      aria-label={`Preview of ${tables.length} tables`}>
      <rect x="0" y="0" width={w} height="16" rx="4" className="mini-stage" />
      {tables.map((t, i) => {
        const cx = (i % cols) * cell + cell / 2, cy = Math.floor(i / cols) * cell + cell / 2 + 22;
        const r = 9 + Math.min(10, (Number(t.capacity) || 0) * 0.8);
        return (
          <g key={i}>
            {t.warm && <circle cx={cx} cy={cy} r={r + 6} className="mini-glow" />}
            <circle cx={cx} cy={cy} r={r} className={t.warm ? "mini-top mini-warm" : "mini-top"} />
            {t.accessible && <circle cx={cx + r * 0.75} cy={cy - r * 0.75} r={4} className="mini-acc" />}
            <text x={cx} y={cy + 3.5} textAnchor="middle" className="mini-n">{t.capacity}</text>
          </g>
        );
      })}
    </svg>
  );
}
