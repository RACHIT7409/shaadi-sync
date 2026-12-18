import { useEffect, useRef, useState } from "react";
import { api, ApiError } from "../api";
import { go } from "../router";
import { ErrorBox } from "../components/Issues";
import { AuthPanel } from "../components/AuthPanel";
import { useAuth, useSignedIn } from "../components/AuthProvider";
import { useToast } from "../components/Toasts";
import { WeddingPhoto } from "../components/WeddingPhoto";
import { MiniHall } from "../components/MiniHall";
import { generateTables, TableEditor } from "../components/TableEditor";
import type { EventSummary, Issue, NewTable } from "../types";

export default function Home() {
  const { ready, enabled, user } = useAuth();
  const signedIn = useSignedIn();
  const toast = useToast();
  const authRef = useRef<HTMLDivElement>(null);
  const [pendingSample, setPendingSample] = useState<30 | 120 | 400 | null>(null);
  const [events, setEvents] = useState<EventSummary[] | null>(null);
  const [listError, setListError] = useState("");
  const [name, setName] = useState("");
  const [count, setCount] = useState(10);
  const [capacity, setCapacity] = useState(8);
  const [warm, setWarm] = useState(3);
  const [accessible, setAccessible] = useState(2);
  const [tables, setTables] = useState<NewTable[]>(() => generateTables(10, 8, 3, 2));
  const [busy, setBusy] = useState("");
  const [error, setError] = useState<{ message: string; issues: Issue[] } | null>(null);

  useEffect(() => {
    if (!signedIn) return;
    setEvents(null);
    setListError("");
    api.listEvents().then((r) => setEvents(r.events)).catch((e) => setListError(e.message));
  }, [signedIn, user?.email]);

  // A sample asked for before signing in runs as soon as the visitor is signed in.
  useEffect(() => {
    if (signedIn && pendingSample) {
      const size = pendingSample;
      setPendingSample(null);
      trySample(size);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [signedIn, pendingSample]);

  // Rebuild the layout whenever the quick-setup numbers change.
  useEffect(() => {
    setTables(generateTables(count, capacity, Math.min(warm, count), Math.min(accessible, count)));
  }, [count, capacity, warm, accessible]);

  async function create() {
    setError(null);
    if (!name.trim()) {
      setError({ message: "Give the event a name first, like “Riya and Kabir's wedding”.", issues: [] });
      return;
    }
    setBusy("create");
    try {
      const r = await api.createEvent(name.trim(), tables);
      go(`/event/${r.event_id}/guests`);
    } catch (e) {
      const err = e as ApiError;
      setError({ message: err.message, issues: err.errors ?? [] });
    } finally {
      setBusy("");
    }
  }

  async function trySample(size: 30 | 120 | 400) {
    if (!signedIn) {
      setPendingSample(size);
      authRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
      toast("Sign in or create a free account first. The sample opens right after.");
      return;
    }
    setError(null);
    setBusy(`sample${size}`);
    try {
      const tablesJson: NewTable[] = await (await fetch(`/samples/tables_${size}.json`)).json();
      const csv = await (await fetch(`/samples/guests_${size}.csv`)).text();
      const r = await api.createEvent(`Sample wedding, ${size} guests`, tablesJson);
      await api.importCsvText(r.event_id, csv);
      go(`/event/${r.event_id}/plan`);
    } catch (e) {
      const err = e as ApiError;
      setError({ message: err.message, issues: err.errors ?? [] });
    } finally {
      setBusy("");
    }
  }

  const num = (v: number, set: (n: number) => void, min: number, max: number, label: string) => (
    <label className="stepper">
      <span>{label}</span>
      <span className="stepper-ctl">
        <button type="button" aria-label={`Fewer ${label.toLowerCase()}`} onClick={() => set(Math.max(min, v - 1))}>−</button>
        <input type="number" value={v} min={min} max={max} onChange={(e) => set(Math.min(max, Math.max(min, +e.target.value || min)))} />
        <button type="button" aria-label={`More ${label.toLowerCase()}`} onClick={() => set(Math.min(max, v + 1))}>+</button>
      </span>
    </label>
  );

  return (
    <>
      <section className="hero">
        <div className="hero-inner">
          <div className="hero-copy">
            <h1>Seat every guest before the chai goes cold.</h1>
            <p>
              Upload the guest list and mark which tables sit by the heaters. Baithak seats wheelchair users at
              accessible tables, keeps feuding relatives apart, keeps families together and puts elders in the warm.
              When a family RSVPs at 9 pm the night before, it fits them in and moves as few people as possible.
            </p>
            <div className="hero-actions">
              <button className="btn btn-primary btn-lg" onClick={() => trySample(120)} disabled={!!busy}>
                {busy === "sample120" ? "Setting up the sample…" : "Try a 120-guest wedding"}
              </button>
              <button className="btn btn-on-dark" onClick={() => trySample(400)} disabled={!!busy}>
                {busy === "sample400" ? "Setting up…" : "Try 400 guests"}
              </button>
            </div>
            <p className="hero-note">
              {enabled && !user ? "The sample guests are made up. A free account keeps your events private." : "The sample guests are made up."}
            </p>
          </div>
          <div className="hero-photo">
            <WeddingPhoto image="wedding-hero.jpg" priority />
          </div>
        </div>
      </section>

      <div className="page">
        {error && <ErrorBox message={error.message} issues={error.issues} />}
        {ready && !signedIn && (
          <div className="signin-section" ref={authRef}>
            <div className="signin-copy signin-photo">
              <WeddingPhoto image="wedding-login.jpg" />
              <div className="signin-photo-copy">
              <h2>Your seating plans stay private</h2>
              <p>Sign in to create events. Only you can see your guest lists, families and keep-apart notes.</p>
              <p>Guests never need an account. They scan the QR code at the venue and type their name.</p>
              {pendingSample && <p className="pending-note">The {pendingSample}-guest sample opens as soon as you're signed in.</p>}
              </div>
            </div>
            <AuthPanel />
          </div>
        )}
        {signedIn && <div className="home-grid">
          <section className="panel">
            <h2>Plan your own event</h2>
            <label className="field">
              <span>Event name</span>
              <input value={name} maxLength={100} placeholder="Riya and Kabir's wedding" onChange={(e) => setName(e.target.value)} />
            </label>
            <div className="quick">
              {num(count, setCount, 1, 200, "Tables")}
              {num(capacity, setCapacity, 1, 30, "Seats per table")}
              {num(warm, setWarm, 0, count, "Warm tables")}
              {num(accessible, setAccessible, 0, count, "Accessible tables")}
            </div>
            <div className="quick-preview">
              <MiniHall tables={tables} />
              <p className="hint">
                Warm tables glow in the plan. Put them near the heaters and away from the open side of the tent.
                You can fine-tune each table below.
              </p>
            </div>
            <details className="fine-tune">
              <summary>Fine-tune each table</summary>
              <TableEditor tables={tables} onChange={setTables} />
            </details>
            <div className="row end">
              <button className="btn btn-primary" onClick={create} disabled={!!busy}>
                {busy === "create" ? "Creating…" : "Create event and add guests"}
              </button>
            </div>
          </section>

          <section className="panel">
            <h2>Your events</h2>
            {listError && <p className="text-bad">{listError}</p>}
            {events === null && !listError && <div className="skeleton-list"><i /><i /><i /></div>}
            {events?.length === 0 && <p className="muted">No events yet. Your events will appear here.</p>}
            <ul className="events">
              {events?.map((e) => (
                <li key={e.event_id}>
                  <a href={`#/event/${e.event_id}/plan`}>
                    <span className="ev-name">{e.name}</span>
                    <span className="ev-date">{new Date(e.created_at).toLocaleDateString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}</span>
                  </a>
                </li>
              ))}
            </ul>
          </section>
        </div>}
      </div>
    </>
  );
}
