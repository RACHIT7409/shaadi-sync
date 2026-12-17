# Step 5 — Baithak web app

React + Vite + TypeScript, hosted on AWS Amplify Hosting (built from `frontend/` on every push).

## Screens
- **Home**: create an event with a quick table builder, or one-click sample weddings (30 / 120 / 400 fictional guests).
- **Seating plan**: hall map (warm tables shaded, wheelchair-accessible tables marked, elders and wheelchair users coloured,
  guests moved by the last re-plan ringed in red), plan score, search a guest, click a table to see who sits there,
  what couldn't be met and why, download CSV, print.
- **Guests**: upload a CSV (direct to S3 with a presigned URL; falls back to sending the text), late RSVPs,
  keep two guests apart, pin a guest to a table, remove a guest.
- **Tables**: edit the layout, with live seat and accessible-seat shortfall warnings.
- **Guest QR**: QR code and link to the public "find your table" page.
- **Find your table** (`#/find/<event_id>`): public, mobile-first, names and table numbers only.

## Run locally
```
cd frontend
npm install
npm run dev
```
The API address is in `frontend/.env.development` and `.env.production`.
