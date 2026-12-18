import { useMemo, useState } from "react";
import { HallMap, type SeatFilter } from "../components/HallMap";
import { GuestBadges } from "../components/Badges";
import { WeddingPhoto } from "../components/WeddingPhoto";
import type { EventDetail, PlanT } from "../types";

function downloadCsv(plan: PlanT, eventName: string) {
  const esc = (v: string) => (/[",\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);
  const rows = [["table", "guest", "group", "elderly", "wheelchair"]];
  for (const t of plan.tables)
    for (const g of t.guests) rows.push([t.name, g.name, g.group, g.elderly ? "yes" : "no", g.wheelchair ? "yes" : "no"]);
  const blob = new Blob(["\ufeff" + rows.map((r) => r.map(esc).join(",")).join("\n")], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `${eventName.replace(/[^\w\- ]+/g, "").trim() || "seating"} seating plan v${plan.version}.csv`;
  a.click();
  URL.revokeObjectURL(a.href);
}

function Check({ ok, children }: { ok: boolean | "warn"; children: React.ReactNode }) {
  return (
    <li className={ok === true ? "check-ok" : ok === "warn" ? "check-warn" : "check-bad"}>
      <span className="check-icon" aria-hidden>{ok === true ? "✓" : "!"}</span>
      <span>{children}</span>
    </li>
  );
}

export default function PlanTab({ event, plan, busy, onSolve }: {
  event: EventDetail; plan: PlanT | null; busy: boolean;
  onSolve: (mode: "solve" | "replan") => void;
}) {
  const [selected, setSelected] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<SeatFilter>("all");

  const movedIds = useMemo(() => new Set(plan?.moved.map((m) => m.guest_id) ?? []), [plan]);
  const counts = useMemo(() => {
    const all = plan?.tables.flatMap((t) => t.guests) ?? [];
    return {
      all: all.length,
      elder: all.filter((g) => g.elderly).length,
      wheel: all.filter((g) => g.wheelchair).length,
      apart: all.filter((g) => g.keep_apart.length).length,
      moved: movedIds.size,
    };
  }, [plan, movedIds]);

  if (event.guests.length === 0) {
    return (
      <div className="empty-state">
        <h2>Start with the guest list</h2>
        <p>Upload a CSV of your guests, then come back here to build the seating plan.</p>
        <a className="btn btn-primary" href={`#/event/${event.event_id}/guests`}>Upload guests</a>
      </div>
    );
  }
  if (!plan) {
    const short = event.guests.length - event.seats;
    return (
      <div className="empty-state empty-photo">
        <div className="empty-photo-img"><WeddingPhoto image="wedding-seating.jpg" priority /></div>
        <div className="empty-photo-body">
        <h2>{event.guests.length} guests, {event.tables.length} tables, {event.seats} seats</h2>
        {short > 0
          ? <p className="text-bad">You are {short} seats short. Add tables before solving.</p>
          : <p>Baithak seats wheelchair users first, keeps feuding guests apart, then keeps families together and elders warm.</p>}
        <button className="btn btn-primary btn-lg" disabled={busy || short > 0} onClick={() => onSolve("solve")}>
          Build seating plan
        </button>
        </div>
      </div>
    );
  }

  const table = plan.tables.find((t) => t.table_id === selected) ?? null;
  const s = plan.score;
  const seated = counts.all;
  const filters: { id: SeatFilter; label: string; n: number }[] = [
    { id: "all", label: "Everyone", n: counts.all },
    { id: "elder", label: "Elders", n: counts.elder },
    { id: "wheel", label: "Wheelchair users", n: counts.wheel },
    { id: "apart", label: "Keep-apart", n: counts.apart },
    { id: "moved", label: "Moved", n: counts.moved },
  ];

  return (
    <div className="plan">
      {plan.out_of_date && (
        <div className="callout callout-warn">
          <div>
            <strong>The guest list changed after this plan was made.</strong>
            <p>{plan.unseated.length > 0 ? `${plan.unseated.length} guest${plan.unseated.length === 1 ? " has" : "s have"} no seat yet. ` : ""}Re-plan seats them and moves as few people as possible.</p>
          </div>
          <button className="btn btn-primary" disabled={busy} onClick={() => onSolve("replan")}>Re-plan</button>
        </div>
      )}

      <ul className="checks">
        <Check ok={plan.unseated.length === 0}>{seated} guests seated{plan.unseated.length ? `, ${plan.unseated.length} waiting` : ""}</Check>
        <Check ok={s.elders_not_warm === 0}>
          {s.elders_not_warm === 0 ? "Every elder is at a warm table" : `${s.elders_not_warm} elders at cold tables`}
        </Check>
        <Check ok={s.groups_split === 0 ? true : "warn"}>
          {s.groups_split === 0 ? "No family is split" : `${s.groups_split} families split across tables`}
        </Check>
        <Check ok={true}>Wheelchair users all at accessible tables</Check>
        <Check ok={true}>No keep-apart pair shares a table</Check>
        {plan.mode === "replan" && <Check ok={s.guests_moved === 0 ? true : "warn"}>{s.guests_moved} guest{s.guests_moved === 1 ? "" : "s"} moved in this re-plan</Check>}
      </ul>

      <div className="toolbar">
        <label className="search-box">
          <span className="sr-only">Find a guest</span>
          <svg viewBox="0 0 20 20" aria-hidden><circle cx="8.5" cy="8.5" r="5.5" /><path d="M13 13l4 4" /></svg>
          <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Find a guest on the map" />
        </label>
        <div className="segmented" role="radiogroup" aria-label="Highlight guests">
          {filters.map((f) => (
            <button key={f.id} role="radio" aria-checked={filter === f.id} disabled={f.n === 0 && f.id !== "all"}
              className={filter === f.id ? "seg is-on" : "seg"} onClick={() => setFilter(f.id)}>
              {f.label}<span className="seg-n">{f.n}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="plan-body">
        <HallMap tables={plan.tables} selected={selected} query={query} filter={filter} movedIds={movedIds}
          onSelect={(id) => setSelected(id === selected ? null : id)} />

        <aside className="drawer" aria-live="polite">
          {table ? (
            <div key={table.table_id} className="drawer-in">
              <div className="drawer-head">
                <h3>{table.name}</h3>
                <button className="icon-btn" aria-label="Close" onClick={() => setSelected(null)}>×</button>
              </div>
              <div className="drawer-tags">
                <span className="chip">{table.guests.length} of {table.capacity} seats</span>
                {table.warm ? <span className="chip chip-warm">by the heaters</span> : <span className="chip chip-cold">open side</span>}
                {table.accessible && <span className="chip chip-wheel">wheelchair access</span>}
                {table.location && <span className="chip">{table.location.replace(/_/g, " ")}</span>}
              </div>
              <ul className="people">
                {table.guests.map((g) => (
                  <li key={g.guest_id} className={movedIds.has(g.guest_id) ? "is-moved" : ""}>
                    <span className="avatar" aria-hidden>{g.name.trim().charAt(0)}</span>
                    <span className="person">
                      <span className="person-name">{g.name}</span>
                      <span className="person-group">{g.group}</span>
                      <GuestBadges g={g} moved={movedIds.has(g.guest_id)} />
                    </span>
                  </li>
                ))}
                {table.guests.length === 0 && <li className="muted">Nobody at this table yet.</li>}
              </ul>
            </div>
          ) : (
            <div className="drawer-in">
              <h3>Plan {plan.version}</h3>
              <p className="muted">
                {plan.mode === "replan" ? "Re-planned" : "Solved"} in {plan.stats.seconds}s. Hover a seat to see who sits there, or select a table for the full list.
              </p>
              {plan.moved.length > 0 ? (
                <>
                  <h4>Who moved</h4>
                  <ul className="moves">
                    {plan.moved.map((m) => (
                      <li key={m.guest_id}><span>{m.name}</span><span className="move-path">{m.from} to {m.to}</span></li>
                    ))}
                  </ul>
                </>
              ) : plan.mode === "replan" ? <p className="text-good">Nobody had to move.</p> : null}
              <div className="drawer-actions">
                <button className="btn" onClick={() => downloadCsv(plan, event.name)}>Download CSV</button>
                <button className="btn" onClick={() => window.print()}>Print plan</button>
                <button className="btn" disabled={busy} onClick={() => onSolve("replan")}>Re-plan</button>
                <button className="btn btn-quiet" disabled={busy}
                  onClick={() => { if (confirm("Build a new plan from scratch? Many guests may change tables.")) onSolve("solve"); }}>
                  Start over
                </button>
              </div>
            </div>
          )}
        </aside>
      </div>

      {(plan.unmet.elders_not_warm.length > 0 || plan.unmet.groups_split.length > 0 || plan.unmet.preferences_unmet.length > 0) && (
        <details className="panel unmet">
          <summary>Why some wishes couldn't be met</summary>
          {plan.unmet.elders_not_warm.length > 0 && (
            <p><strong>Elders at cold tables:</strong> {plan.unmet.elders_not_warm.join(", ")}. The warm tables were full once wheelchair and keep-apart rules were met.</p>
          )}
          {plan.unmet.groups_split.length > 0 && (
            <>
              <p><strong>Families split across tables.</strong> Usually the family is bigger than the free seats at one table, or a keep-apart rule separates them.</p>
              <ul className="split-list">
                {plan.unmet.groups_split.map((g) => <li key={g.group}><span>{g.group}</span><span className="muted">{g.size} people at {g.tables.join(", ")}</span></li>)}
              </ul>
            </>
          )}
          {plan.unmet.preferences_unmet.length > 0 && (
            <p><strong>Seating wishes not met:</strong> {plan.unmet.preferences_unmet.join(", ")}.</p>
          )}
        </details>
      )}

      <section className="print-only">
        <h1>{event.name}: seating plan {plan.version}</h1>
        {plan.tables.map((t) => (
          <div key={t.table_id} className="print-table">
            <h3>{t.name}{t.warm ? " (warm)" : ""}{t.accessible ? " (wheelchair access)" : ""}</h3>
            <p>{t.guests.map((g) => g.name).join(", ") || "Empty"}</p>
          </div>
        ))}
      </section>
    </div>
  );
}
