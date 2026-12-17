import { useRef, useState } from "react";
import type { GuestT, PlanTable } from "../types";

export type SeatFilter = "all" | "elder" | "wheel" | "moved" | "apart";

interface Props {
  tables: PlanTable[];
  selected: string | null;
  query: string;
  filter: SeatFilter;
  movedIds: Set<string>;
  onSelect: (tableId: string) => void;
}

function matches(g: GuestT, filter: SeatFilter, moved: Set<string>) {
  switch (filter) {
    case "elder": return g.elderly;
    case "wheel": return g.wheelchair;
    case "moved": return moved.has(g.guest_id);
    case "apart": return g.keep_apart.length > 0;
    default: return true;
  }
}

type Hover = { g: GuestT; table: string; x: number; y: number } | null;

export function HallMap({ tables, selected, query, filter, movedIds, onSelect }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const [hover, setHover] = useState<Hover>(null);
  const q = query.trim().toLowerCase();
  const searching = q.length >= 2;

  const showTip = (e: React.MouseEvent, g: GuestT, table: string) => {
    const box = ref.current?.getBoundingClientRect();
    if (!box) return;
    setHover({ g, table, x: e.clientX - box.left, y: e.clientY - box.top });
  };

  return (
    <div className="hall" ref={ref} onMouseLeave={() => setHover(null)}>
      <div className="hall-stage"><span>Stage and mandap</span></div>
      <div className="hall-grid">
        {tables.map((t) => {
          const hit = searching && t.guests.some((g) => g.name.toLowerCase().includes(q));
          const dim = searching && !hit;
          const size = 140, c = 70, r = 34, ring = r + 17;
          const n = Math.min(Math.max(t.capacity, 1), 24);
          const full = t.guests.length >= t.capacity;
          return (
            <button key={t.table_id}
              className={`hall-table ${selected === t.table_id ? "is-selected" : ""} ${dim ? "is-dim" : ""} ${hit ? "is-hit" : ""}`}
              onClick={() => onSelect(t.table_id)} aria-pressed={selected === t.table_id}
              aria-label={`${t.name}: ${t.guests.length} of ${t.capacity} seats taken${t.warm ? ", warm table" : ""}${t.accessible ? ", wheelchair accessible" : ""}`}>
              <svg viewBox={`0 0 ${size} ${size}`} aria-hidden>
                <defs>
                  <radialGradient id={`glow-${t.table_id}`}>
                    <stop offset="0%" stopColor="#f2a516" stopOpacity="0.55" />
                    <stop offset="60%" stopColor="#f2a516" stopOpacity="0.12" />
                    <stop offset="100%" stopColor="#f2a516" stopOpacity="0" />
                  </radialGradient>
                </defs>
                {t.warm && <circle cx={c} cy={c} r={68} fill={`url(#glow-${t.table_id})`} className="heater-glow" />}
                <circle cx={c} cy={c} r={r} className={t.warm ? "top top-warm" : "top top-cold"} />
                {Array.from({ length: n }, (_, i) => {
                  const a = (i / n) * Math.PI * 2 - Math.PI / 2;
                  const g = t.guests[i];
                  const on = g ? matches(g, filter, movedIds) : filter === "all";
                  const lit = g && searching && g.name.toLowerCase().includes(q);
                  const cls = [
                    "seat",
                    !g ? "seat-empty" : g.wheelchair ? "seat-wheel" : g.elderly ? "seat-elder" : "seat-guest",
                    g && movedIds.has(g.guest_id) ? "seat-moved" : "",
                    !on ? "seat-off" : "",
                    lit ? "seat-lit" : "",
                  ].join(" ");
                  return (
                    <circle key={i} cx={c + ring * Math.cos(a)} cy={c + ring * Math.sin(a)} r={8} className={cls}
                      onMouseEnter={g ? (e) => showTip(e, g, t.name) : undefined}
                      onMouseMove={g ? (e) => showTip(e, g, t.name) : undefined}
                      onMouseLeave={() => setHover(null)} />
                  );
                })}
                <text x={c} y={c - 2} textAnchor="middle" className="top-name">{t.name.replace(/^Table\s*/i, "")}</text>
                <text x={c} y={c + 15} textAnchor="middle" className={`top-count ${full ? "is-full" : ""}`}>{t.guests.length}/{t.capacity}</text>
                {t.accessible && (
                  <g className="acc-badge" transform={`translate(${size - 26} 6)`}>
                    <circle cx="10" cy="10" r="10" />
                    <text x="10" y="14.5" textAnchor="middle">♿</text>
                  </g>
                )}
              </svg>
            </button>
          );
        })}
      </div>
      <div className="hall-floor-note">Glowing tables sit by the heaters. Frosted tables are on the open side.</div>
      {hover && (
        <div className="seat-tip" style={{ left: hover.x, top: hover.y }}>
          <strong>{hover.g.name}</strong>
          <span>{hover.g.group || "No family group"}</span>
          <span className="tip-meta">
            {hover.table}
            {hover.g.elderly && <em className="chip chip-elder">elderly</em>}
            {hover.g.wheelchair && <em className="chip chip-wheel">wheelchair</em>}
            {movedIds.has(hover.g.guest_id) && <em className="chip chip-moved">moved</em>}
          </span>
        </div>
      )}
    </div>
  );
}
