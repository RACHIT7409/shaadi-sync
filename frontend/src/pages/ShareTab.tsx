import { useEffect, useState } from "react";
import QRCode from "qrcode";
import { findUrl } from "../router";
import { useToast } from "../components/Toasts";
import { WeddingPhoto } from "../components/WeddingPhoto";
import type { EventDetail } from "../types";

export default function ShareTab({ event, hasPlan }: { event: EventDetail; hasPlan: boolean }) {
  const toast = useToast();
  const url = findUrl(event.event_id);
  const [qr, setQr] = useState("");
  useEffect(() => {
    QRCode.toDataURL(url, { width: 560, margin: 1, color: { dark: "#1c2150", light: "#ffffff" } }).then(setQr);
  }, [url]);

  return (
    <div className="share">
      <section className="panel share-info">
        <div className="share-intro">
          <WeddingPhoto image="wedding-welcome.jpg" className="share-welcome-photo" />
          <div>
        <h2>Let guests find their own table</h2>
        <p>Print this card for the entrance. Guests scan it with their phone camera, type their name, and see their table number. They don't need an account.</p>
        <p className="hint">The page shows only guest names and table numbers. Families, needs and keep-apart notes stay private.</p>
          </div>
        </div>
        {!hasPlan && <div className="callout callout-warn"><div>Build a seating plan first. Until then, guests will see “Seating is not ready yet.”</div></div>}
        <div className="copy-row">
          <input readOnly value={url} aria-label="Link for guests" onFocus={(e) => e.target.select()} />
          <button className="btn" onClick={async () => { await navigator.clipboard.writeText(url); toast("Link copied."); }}>Copy link</button>
          <a className="btn btn-quiet" href={`#/find/${event.event_id}`} target="_blank" rel="noreferrer">Open guest page</a>
        </div>
      </section>
      <figure className="qr-card">
        <div className="qr-card-head">Welcome to</div>
        <div className="qr-card-title">{event.name}</div>
        {qr ? <img src={qr} alt={`QR code that opens the find-your-table page for ${event.name}`} /> : <div className="qr-blank" />}
        <figcaption>Scan to find your table</figcaption>
        {qr && <a className="btn" href={qr} download="find-your-table-qr.png">Download QR image</a>}
      </figure>
    </div>
  );
}
