import { useMemo, useRef, useState } from "react";
import { api, ApiError, uploadGuestCsv } from "../api";
import { ErrorBox } from "../components/Issues";
import { GuestBadges } from "../components/Badges";
import { useToast } from "../components/Toasts";
import { PhotoBanner } from "../components/PhotoBanner";
import type { EventDetail, Issue, NewGuest } from "../types";

const TEMPLATE =
  "guest_id,name,group,elderly,wheelchair,keep_apart,preferred_location\n" +
  "G0001,Asha Sharma,Sharma family,yes,no,,indoor\n" +
  "G0002,Mohan Verma,Verma family,no,no,Sohan Gupta,\n" +
  "G0003,Sohan Gupta,Gupta family,no,yes,,\n";

type Err = { message: string; issues: Issue[] } | null;
const blankGuest = (): NewGuest => ({ name: "", group: "", elderly: false, wheelchair: false, keep_apart: [], preferred_location: "" });

export default function GuestsTab({ event, reload }: {
  event: EventDetail; reload: () => Promise<void>;
}) {
  const toast = useToast();
  const notify = (msg: string) => toast(msg);
  const fileRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [uploadErr, setUploadErr] = useState<Err>(null);
  const [uploading, setUploading] = useState(false);
  const [draft, setDraft] = useState<NewGuest>(blankGuest);
  const [apartText, setApartText] = useState("");
  const [queue, setQueue] = useState<NewGuest[]>([]);
  const [addErr, setAddErr] = useState<Err>(null);
  const [apartA, setApartA] = useState("");
  const [apartB, setApartB] = useState("");
  const [apartErr, setApartErr] = useState("");
  const [q, setQ] = useState("");
  const [busyRow, setBusyRow] = useState("");

  const byName = useMemo(() => new Map(event.guests.map((g) => [g.name.toLowerCase(), g])), [event.guests]);
  const byId = useMemo(() => new Map(event.guests.map((g) => [g.guest_id, g])), [event.guests]);
  const groups = useMemo(() => [...new Set(event.guests.map((g) => g.group).filter(Boolean))].sort(), [event.guests]);
  const locations = useMemo(() => [...new Set(event.tables.map((t) => t.location).filter(Boolean))].sort(), [event.tables]);
  const shown = useMemo(() => {
    const query = q.trim().toLowerCase();
    return query ? event.guests.filter((g) => `${g.name} ${g.group}`.toLowerCase().includes(query)) : event.guests;
  }, [event.guests, q]);

  function pick(f: File | undefined | null) {
    setUploadErr(null);
    if (!f) return;
    if (!/\.csv$/i.test(f.name) && f.type !== "text/csv") {
      setUploadErr({ message: `${f.name} is not a CSV file. In Excel, use Save as, then CSV UTF-8.`, issues: [] });
      return;
    }
    setFile(f);
  }

  async function upload() {
    setUploadErr(null);
    if (!file) { setUploadErr({ message: "Choose a CSV file first.", issues: [] }); return; }
    if (event.guests.length && !confirm(`Replace all ${event.guests.length} guests with this file? The current plan will need a fresh solve.`)) return;
    setUploading(true);
    try {
      const r = await uploadGuestCsv(event.event_id, file);
      if (fileRef.current) fileRef.current.value = "";
      setFile(null);
      await reload();
      notify(`Imported ${r.guests} guests.${r.warnings.length ? " " + r.warnings.join(" ") : ""}`);
    } catch (e) {
      const err = e as ApiError;
      setUploadErr({ message: err.message, issues: err.errors ?? [] });
    } finally {
      setUploading(false);
    }
  }

  function queueGuest() {
    setAddErr(null);
    if (!draft.name.trim()) { setAddErr({ message: "Name is required.", issues: [] }); return; }
    const keep = apartText.split(";").map((s) => s.trim()).filter(Boolean);
    setQueue([...queue, { ...draft, name: draft.name.trim(), group: draft.group.trim(), keep_apart: keep }]);
    setDraft({ ...blankGuest(), group: draft.group });
    setApartText("");
  }

  async function saveQueue() {
    setAddErr(null);
    try {
      const r = await api.addGuests(event.event_id, queue);
      setQueue([]);
      await reload();
      notify(`Added ${r.added.length} guest${r.added.length === 1 ? "" : "s"}. Re-plan to give them seats.`);
    } catch (e) {
      const err = e as ApiError;
      setAddErr({ message: err.message, issues: err.errors ?? [] });
    }
  }

  async function addApart() {
    setApartErr("");
    const a = byName.get(apartA.trim().toLowerCase()), b = byName.get(apartB.trim().toLowerCase());
    if (!a || !b) { setApartErr("Pick two guests from the list."); return; }
    if (a.guest_id === b.guest_id) { setApartErr("Pick two different guests."); return; }
    try {
      await api.keepApart(event.event_id, a.guest_id, b.guest_id);
      setApartA(""); setApartB("");
      await reload();
      notify(`${a.name} and ${b.name} will never share a table. Re-plan to apply.`);
    } catch (e) {
      setApartErr((e as ApiError).message);
    }
  }

  async function remove(id: string, name: string) {
    if (!confirm(`Remove ${name} from the guest list?`)) return;
    setBusyRow(id);
    try {
      await api.deleteGuest(event.event_id, id);
      await reload();
      notify(`${name} removed. Their seat is now free.`);
    } catch (e) {
      toast((e as ApiError).message, "error");
    } finally {
      setBusyRow("");
    }
  }

  async function pin(id: string, tableId: string) {
    setBusyRow(id);
    try {
      await api.pin(event.event_id, id, tableId || null);
      await reload();
    } catch (e) {
      toast((e as ApiError).message, "error");
    } finally {
      setBusyRow("");
    }
  }

  const templateHref = `data:text/csv;charset=utf-8,${encodeURIComponent(TEMPLATE)}`;

  return (
    <div className="stack-lg">
      <PhotoBanner image="wedding-guests.jpg" title={event.guests.length ? `${event.guests.length} guests on the list` : "Who's coming?"}>
        Upload the list, add late RSVPs, and mark who must never share a table.
      </PhotoBanner>
      <datalist id="guest-names">{event.guests.map((g) => <option key={g.guest_id} value={g.name} />)}</datalist>
      <datalist id="group-names">{groups.map((g) => <option key={g} value={g} />)}</datalist>
      <datalist id="locations">{locations.map((l) => <option key={l} value={l} />)}</datalist>

      <div className="two-col">
        <section className="panel">
          <h2>{event.guests.length ? "Replace the guest list" : "Upload your guest list"}</h2>
          <div className={`dropzone ${dragging ? "is-drag" : ""} ${file ? "has-file" : ""}`}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => { e.preventDefault(); setDragging(false); pick(e.dataTransfer.files?.[0]); }}
            onClick={() => fileRef.current?.click()} role="button" tabIndex={0}
            onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") fileRef.current?.click(); }}>
            <input ref={fileRef} type="file" accept=".csv,text/csv" hidden onChange={(e) => pick(e.target.files?.[0])} />
            <svg viewBox="0 0 24 24" aria-hidden><path d="M12 16V4m0 0l-4 4m4-4l4 4M4 16v3a1 1 0 001 1h14a1 1 0 001-1v-3" /></svg>
            {file ? (
              <p><strong>{file.name}</strong><span>{(file.size / 1024).toFixed(1)} KB, ready to check</span></p>
            ) : (
              <p><strong>Drop a CSV here</strong><span>or click to choose a file</span></p>
            )}
          </div>
          <div className="row">
            <button className="btn btn-primary" onClick={upload} disabled={uploading || !file}>
              {uploading ? "Checking every row…" : event.guests.length ? "Check and replace" : "Check and upload"}
            </button>
            <a className="btn btn-quiet" href={templateHref} download="baithak-guest-template.csv">Download template</a>
          </div>
          <p className="hint">
            Columns: <code>name</code>, <code>group</code>, <code>elderly</code>, <code>wheelchair</code>, <code>keep_apart</code>,
            and optionally <code>guest_id</code> and <code>preferred_location</code>. Separate keep-apart names with a semicolon.
            Hindi names work. Nothing is saved unless every row is valid.
          </p>
          {uploadErr && <ErrorBox message={uploadErr.message} issues={uploadErr.issues} />}
        </section>

        <section className="panel">
          <h2>Add late RSVPs</h2>
          <p className="hint">Add guests one by one, then save them together. Re-plan afterwards to give them seats.</p>
          <div className="form-grid">
            <label className="field"><span>Name</span>
              <input value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} placeholder="Kamla Devi" /></label>
            <label className="field"><span>Family / group</span>
              <input list="group-names" value={draft.group} onChange={(e) => setDraft({ ...draft, group: e.target.value })} placeholder="Verma family" /></label>
            <label className="field"><span>Keep apart from (names, ; separated)</span>
              <input list="guest-names" value={apartText} onChange={(e) => setApartText(e.target.value)} /></label>
            <label className="field"><span>Preferred location</span>
              <input list="locations" value={draft.preferred_location} onChange={(e) => setDraft({ ...draft, preferred_location: e.target.value })} /></label>
            <label className="check"><input type="checkbox" checked={draft.elderly} onChange={(e) => setDraft({ ...draft, elderly: e.target.checked })} /> Elderly</label>
            <label className="check"><input type="checkbox" checked={draft.wheelchair} onChange={(e) => setDraft({ ...draft, wheelchair: e.target.checked })} /> Wheelchair user</label>
          </div>
          <div className="row">
            <button className="btn" onClick={queueGuest}>+ Add to list</button>
            {queue.length > 0 && <button className="btn btn-primary" onClick={saveQueue}>Save {queue.length} guest(s)</button>}
          </div>
          {queue.length > 0 && (
            <ul className="chips">
              {queue.map((g, i) => (
                <li key={i}>{g.name}{g.elderly && " · elderly"}{g.wheelchair && " · ♿"}
                  <button className="btn-link" aria-label={`Remove ${g.name}`} onClick={() => setQueue(queue.filter((_, n) => n !== i))}>×</button></li>
              ))}
            </ul>
          )}
          {addErr && <ErrorBox message={addErr.message} issues={addErr.issues} />}
          {addErr && addErr.issues.length > 0 && <p className="muted small">Row = position in the list of guests you are adding.</p>}
        </section>
      </div>

      <section className="panel">
        <h2>Keep two guests apart</h2>
        <p className="hint">They will never share a table. Re-plan to apply it to the current plan.</p>
        <div className="row">
          <input list="guest-names" value={apartA} onChange={(e) => setApartA(e.target.value)} placeholder="First guest" aria-label="First guest" />
          <span className="muted">and</span>
          <input list="guest-names" value={apartB} onChange={(e) => setApartB(e.target.value)} placeholder="Second guest" aria-label="Second guest" />
          <button className="btn" onClick={addApart}>Keep apart</button>
        </div>
        {apartErr && <p className="error-text">{apartErr}</p>}
      </section>

      <section className="panel">
        <div className="row between">
          <h2>Guests ({event.guests.length})</h2>
          <input className="input-search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search name or family…" aria-label="Search guests" />
        </div>
        {event.guests.length === 0 ? (
          <p className="muted">No guests yet. Upload a CSV above.</p>
        ) : (
          <div className="table-wrap">
            <table className="data">
              <thead><tr><th>Name</th><th>Family</th><th>Needs</th><th>Kept apart from</th><th>Pin to table</th><th /></tr></thead>
              <tbody>
                {shown.slice(0, 500).map((g) => (
                  <tr key={g.guest_id}>
                    <td>{g.name}</td>
                    <td className="muted">{g.group}</td>
                    <td><GuestBadges g={{ ...g, keep_apart: [], pinned_table: null }} /></td>
                    <td className="small">{g.keep_apart.map((id) => byId.get(id)?.name ?? id).join(", ")}</td>
                    <td>
                      <select value={g.pinned_table ?? ""} disabled={busyRow === g.guest_id}
                        onChange={(e) => pin(g.guest_id, e.target.value)} aria-label={`Pin ${g.name}`}>
                        <option value="">Not pinned</option>
                        {event.tables.map((t) => (
                          <option key={t.table_id} value={t.table_id} disabled={g.wheelchair && !t.accessible}>
                            {t.name}{t.accessible ? " ♿" : ""}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td><button className="btn-link danger" disabled={busyRow === g.guest_id} onClick={() => remove(g.guest_id, g.name)}>Remove</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
