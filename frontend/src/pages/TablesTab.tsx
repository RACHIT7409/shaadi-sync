import { useState } from "react";
import { api, ApiError } from "../api";
import { ErrorBox } from "../components/Issues";
import { MiniHall } from "../components/MiniHall";
import { TableEditor } from "../components/TableEditor";
import { useToast } from "../components/Toasts";
import { PhotoBanner } from "../components/PhotoBanner";
import type { EventDetail, Issue, NewTable } from "../types";

export default function TablesTab({ event, reload }: { event: EventDetail; reload: () => Promise<void> }) {
  const toast = useToast();
  const [tables, setTables] = useState<NewTable[]>(() => event.tables.map((t) => ({ ...t })));
  const [err, setErr] = useState<{ message: string; issues: Issue[] } | null>(null);
  const [saving, setSaving] = useState(false);
  const seats = tables.reduce((s, t) => s + (Number(t.capacity) || 0), 0);
  const warmSeats = tables.filter((t) => t.warm).reduce((s, t) => s + (Number(t.capacity) || 0), 0);
  const accSeats = tables.filter((t) => t.accessible).reduce((s, t) => s + (Number(t.capacity) || 0), 0);
  const guests = event.guests.length;
  const elders = event.guests.filter((g) => g.elderly).length;
  const wheel = event.guests.filter((g) => g.wheelchair).length;
  const dirty = JSON.stringify(tables) !== JSON.stringify(event.tables);

  async function save() {
    setErr(null);
    setSaving(true);
    try {
      await api.putTables(event.event_id, tables);
      await reload();
      toast("Tables saved. Re-plan to use the new layout.");
    } catch (e) {
      const x = e as ApiError;
      setErr({ message: x.message, issues: x.errors ?? [] });
    } finally {
      setSaving(false);
    }
  }

  const meter = (have: number, need: number, label: string) => (
    <div className={`meter ${have < need ? "is-short" : ""}`}>
      <div className="meter-top"><span>{label}</span><b>{have} for {need}</b></div>
      <div className="meter-bar"><i style={{ width: `${need ? Math.min(100, (have / need) * 100) : 100}%` }} /></div>
      {have < need && <span className="meter-note">{need - have} short</span>}
    </div>
  );

  return (
    <div className="stack-lg">
    <PhotoBanner image="table-setup.jpg" title="Set up the hall">
      Mark the tables near the heaters and the ones with wheelchair access. The preview updates as you go.
    </PhotoBanner>
    <div className="tables-layout">
      <section className="panel">
        <div className="row between">
          <h2>Table layout</h2>
          <button className="btn btn-primary" onClick={save} disabled={saving || !dirty}>
            {saving ? "Saving…" : dirty ? "Save tables" : "Saved"}
          </button>
        </div>
        <TableEditor tables={tables} onChange={setTables} />
        {err && <ErrorBox message={err.message} issues={err.issues} />}
      </section>
      <aside className="panel preview">
        <h3>Preview</h3>
        <MiniHall tables={tables} />
        {meter(seats, guests, "Seats for guests")}
        {meter(warmSeats, elders, "Warm seats for elders")}
        {meter(accSeats, wheel, "Accessible seats for wheelchair users")}
        <p className="hint">Elders who don't fit at warm tables still get seats, just on the open side.</p>
      </aside>
    </div>
    </div>
  );
}
