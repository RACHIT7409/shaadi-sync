# Step 4 — Baithak API on AWS

Two Lambdas behind one HTTP API, all in ap-southeast-2 (Sydney):

- **ApiFunction** answers every request quickly and never runs the solver itself.
- **SolverFunction** (60 s timeout, 1 GB memory) runs one solve or re-plan job,
  started asynchronously, so a big plan never hits the API timeout.
- **DynamoDB** (one table) stores events, tables, guests, plans and jobs.
- **S3** (private bucket) receives guest CSVs through 5-minute presigned upload URLs;
  uploads are deleted after 1 day.

## Routes

| Method | Path | What it does |
|---|---|---|
| GET | /health | Lambda can reach DynamoDB |
| GET | /events | Your events, newest first |
| POST | /events | Create an event: `{name, tables: [...]}` |
| GET | /events/{event_id} | Event, tables, guests, current plan version |
| PUT | /events/{event_id}/tables | Replace the table layout (e.g. add a table) |
| POST | /events/{event_id}/upload-url | Presigned S3 URL for a CSV upload |
| POST | /events/{event_id}/guests/import | Replace the guest list: `{key}` (S3 upload) or `{csv}` (text) |
| POST | /events/{event_id}/guests | Late RSVPs: `{guests: [{name, group, elderly, wheelchair, keep_apart: [names]}]}` |
| DELETE | /events/{event_id}/guests/{guest_id} | Cancellation |
| PUT | /events/{event_id}/guests/{guest_id}/pin | `{table_id}` to pin, `{table_id: null}` to unpin |
| POST | /events/{event_id}/keep-apart | `{guest_a, guest_b}` (guest ids) |
| POST | /events/{event_id}/solve | `{mode: "solve" or "replan"}`, returns 202 + job_id |
| GET | /events/{event_id}/jobs/{job_id} | running, done, infeasible (with reasons) or failed |
| GET | /events/{event_id}/plan | Tables with seated guests, score, unmet goals, moved guests |
| GET | /find?event_id=..&q=.. | Public: name and table only, 3+ letters, max 5 matches |

## Safety rules built in

- Nothing is saved unless the whole input is valid; errors name the row and column.
- One job per event at a time (409 if another is running; a stuck job frees itself after 2 minutes).
- Plans are versioned. A plan is saved only if nobody saved another meanwhile.
- An infeasible job keeps the old plan and explains why.
- Every event belongs to its owner; other users get 404. Login (Cognito) plugs in on Saturday.
- The public finder is rate-limited (10 requests/second) and shows only names and table names.

## Test

Local (fake AWS with moto): `python -m pytest -q tests`
Deployed: `powershell -ExecutionPolicy Bypass -File scripts\smoke_test.ps1 -ApiUrl <ApiUrl>`
