import { useState } from "react";
import { api, ApiError } from "../api";
import { Mark } from "../components/Mark";
import { WeddingPhoto } from "../components/WeddingPhoto";

export default function FindPage({ eventId }: { eventId: string }) {
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const [event, setEvent] = useState("");
  const [matches, setMatches] = useState<{ name: string; table: string }[] | null>(null);
  const [more, setMore] = useState(false);
  const [error, setError] = useState("");

  async function search(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    if (q.trim().length < 3) {
      setError("Type at least 3 letters of your name.");
      return;
    }
    setBusy(true);
    try {
      const r = await api.find(eventId, q.trim());
      setEvent(r.event);
      setMatches(r.matches);
      setMore(r.more);
    } catch (err) {
      setMatches(null);
      setError((err as ApiError).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="find">
      <div className="find-layout">
        <WeddingPhoto image="wedding-welcome.jpg" className="find-welcome-photo" priority />
        <div className="find-card">
        <div className="find-brand"><Mark size={34} /> Baithak</div>
        <h1>Find your table</h1>
        {event && <p className="find-event">{event}</p>}
        <form onSubmit={search} className="find-form">
          <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder="Your name or surname"
            aria-label="Your name" autoComplete="name" />
          <button className="btn btn-primary btn-lg" disabled={busy}>{busy ? "Looking…" : "Find my table"}</button>
        </form>
        {error && <p className="find-msg">{error}</p>}
        {matches && matches.length === 0 && <p className="find-msg">No guest by that name. Try your surname, or ask at the welcome desk.</p>}
        {matches && matches.length > 0 && (
          <ul className="find-results">
            {matches.map((m) => (
              <li key={m.name}>
                <span className="fr-name">{m.name}</span>
                <span className="fr-table">{m.table}</span>
              </li>
            ))}
          </ul>
        )}
        {more && <p className="find-msg">More guests match. Type more of your name.</p>}
        </div>
      </div>
    </div>
  );
}
