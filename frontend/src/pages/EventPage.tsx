import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError, sleep } from "../api";
import type { EventDetail, JobT, PlanT } from "../types";
import { useToast } from "../components/Toasts";
import { SolveOverlay } from "../components/SolveOverlay";
import { AuthPanel } from "../components/AuthPanel";
import { useAuth, useSignedIn } from "../components/AuthProvider";
import PlanTab from "./PlanTab";
import GuestsTab from "./GuestsTab";
import TablesTab from "./TablesTab";
import ShareTab from "./ShareTab";

const TABS = [
  { id: "plan", label: "Seating plan" },
  { id: "guests", label: "Guests" },
  { id: "tables", label: "Tables" },
  { id: "share", label: "Guest QR" },
];

export default function EventPage({ eventId, tab }: { eventId: string; tab: string }) {
  const { ready } = useAuth();
  const signedIn = useSignedIn();
  if (!ready) return <div className="page"><div className="skeleton-head" /><div className="skeleton-body" /></div>;
  if (!signedIn) {
    return (
      <div className="page narrow">
        <AuthPanel intro="Sign in to open this event. Only the organiser who created it can see it." />
      </div>
    );
  }
  return <EventView eventId={eventId} tab={tab} />;
}

function EventView({ eventId, tab }: { eventId: string; tab: string }) {
  const toast = useToast();
  const [event, setEvent] = useState<EventDetail | null>(null);
  const [plan, setPlan] = useState<PlanT | null>(null);
  const [loadError, setLoadError] = useState("");
  const [running, setRunning] = useState<null | "solve" | "replan">(null);
  const [blocked, setBlocked] = useState<string[] | null>(null);
  const alive = useRef(true);
  const watching = useRef<string | null>(null);

  const reload = useCallback(async () => {
    const ev = await api.getEvent(eventId);
    let p: PlanT | null = null;
    if (ev.current_plan) {
      try { p = await api.plan(eventId); } catch (e) { if ((e as ApiError).status !== 404) throw e; }
    }
    if (!alive.current) return;
    setEvent(ev);
    setPlan(p);
  }, [eventId]);

  const waitFor = useCallback(async (jobId: string, mode: "solve" | "replan") => {
    if (watching.current === jobId) return;
    watching.current = jobId;
    setRunning(mode);
    setBlocked(null);
    const started = Date.now();
    try {
      let job: JobT | null = null;
      for (let i = 0; i < 80 && alive.current; i++) {
        await sleep(i < 4 ? 700 : 1500);
        job = await api.job(eventId, jobId);
        if (job.status !== "running") break;
      }
      // Let the progress steps play for a moment, so a fast solve still reads as work done.
      const minShow = 2200 - (Date.now() - started);
      if (minShow > 0) await sleep(minShow);
      if (!alive.current) return;
      if (!job || job.status === "running") {
        toast("The solver is taking longer than usual. Try again in a minute.", "error");
      } else if (job.status === "done") {
        const moved = job.result?.moved ?? 0;
        toast(job.result?.mode === "replan"
          ? (moved === 0 ? "Re-plan done. Nobody had to move." : `Re-plan done. ${moved} guest${moved === 1 ? "" : "s"} moved.`)
          : "Seating plan ready.");
      } else if (job.status === "infeasible") {
        setBlocked(job.result?.reasons ?? ["No plan can follow every rule."]);
      } else {
        toast(job.result?.error ?? "The solver stopped unexpectedly. Try again.", "error");
      }
      await reload();
    } catch (e) {
      toast((e as ApiError).message, "error");
    } finally {
      watching.current = null;
      if (alive.current) setRunning(null);
    }
  }, [eventId, reload, toast]);

  useEffect(() => {
    alive.current = true;
    setLoadError("");
    reload().catch((e) => setLoadError((e as ApiError).message));
    return () => { alive.current = false; };
  }, [reload]);

  useEffect(() => {
    if (event?.active_job) waitFor(event.active_job, "solve");
  }, [event?.active_job, waitFor]);

  async function solve(mode: "solve" | "replan") {
    try {
      const r = await api.solve(eventId, mode);
      await waitFor(r.job_id, mode);
    } catch (e) {
      toast((e as ApiError).message, "error");
    }
  }

  if (loadError) {
    return (
      <div className="page">
        <div className="callout callout-bad"><div><strong>{loadError}</strong><p><a href="#/">Back to your events</a></p></div></div>
      </div>
    );
  }
  if (!event) return <div className="page"><div className="skeleton-head" /><div className="skeleton-body" /></div>;

  const short = event.guests.length - event.seats;
  const primary = !event.guests.length ? null
    : plan ? { label: plan.out_of_date ? "Re-plan" : "Re-plan", mode: "replan" as const }
    : { label: "Build seating plan", mode: "solve" as const };

  return (
    <div className="event">
      <section className="event-band">
        <div className="event-band-inner">
          <div className="event-title">
            <h1>{event.name}</h1>
            <div className="facts">
              <span className="fact"><b>{event.guests.length}</b> guests</span>
              <span className="fact"><b>{event.tables.length}</b> tables</span>
              <span className={`fact ${short > 0 ? "fact-bad" : ""}`}><b>{event.seats}</b> seats{short > 0 ? `, ${short} short` : ""}</span>
              {plan && <span className="fact"><b>Plan {plan.version}</b>{plan.out_of_date ? " needs re-plan" : " is current"}</span>}
            </div>
          </div>
          {primary && (
            <button className="btn btn-primary btn-lg" disabled={!!running || short > 0} onClick={() => solve(primary.mode)}>
              {primary.label}
            </button>
          )}
        </div>
        <nav className="tabs" role="tablist" aria-label="Event sections">
          {TABS.map((t) => (
            <a key={t.id} role="tab" aria-selected={tab === t.id} className={tab === t.id ? "tab is-on" : "tab"}
              href={`#/event/${eventId}/${t.id}`}>
              {t.label}
              {t.id === "guests" && <span className="tab-n">{event.guests.length}</span>}
            </a>
          ))}
        </nav>
      </section>

      <div className="page">
        {blocked && (
          <div className="callout callout-bad" role="alert">
            <div>
              <strong>No seating plan can follow every rule. Your last plan is unchanged.</strong>
              <ul>{blocked.map((r, i) => <li key={i}>{r}</li>)}</ul>
              <p>Fix it on the <a href={`#/event/${eventId}/tables`}>Tables</a> or <a href={`#/event/${eventId}/guests`}>Guests</a> tab, then try again.</p>
            </div>
            <button className="icon-btn" aria-label="Dismiss" onClick={() => setBlocked(null)}>×</button>
          </div>
        )}
        <div className="tab-body">
          {running && <SolveOverlay mode={running} />}
          {tab === "guests" ? <GuestsTab event={event} reload={reload} />
            : tab === "tables" ? <TablesTab key={event.tables.map((t) => `${t.table_id}${t.capacity}${t.warm}${t.accessible}`).join()} event={event} reload={reload} />
            : tab === "share" ? <ShareTab event={event} hasPlan={!!plan} />
            : <PlanTab event={event} plan={plan} busy={!!running} onSolve={solve} />}
        </div>
      </div>
    </div>
  );
}
