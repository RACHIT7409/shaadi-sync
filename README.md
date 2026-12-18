# Baithak · winter-wedding seating, solved

**Seat 400 guests at a cold winter wedding in seconds, and fit in a family that RSVPs at 9 pm the night before while moving as few people as possible.**

**Live app:** https://baithak-wo2ydv.amplify.app &nbsp;·&nbsp; **Demo video:** _add your YouTube link here_ &nbsp;·&nbsp; Built for **WeMakeDevs × AWS Winter Hacks 2026**

![Baithak seating plan: a night-time wedding tent seen from above, with heater tables glowing](docs/images/plan.png)

---

## The problem

Priya is organising her sister's January wedding in Lucknow: **400 guests, 51 round tables, an open-sided shamiana on a 6 °C night.**

- Dadi and the older relatives need the tables near the heaters, away from the open side.
- Two relatives use wheelchairs and need tables with clear access.
- Two uncles must never share a table.
- Families want to sit together.

She does this by hand on a spreadsheet. Then at 9 pm the night before, a family of six confirms. Moving anyone risks breaking every rule above, so the chart gets redone from scratch.

## What Baithak does

1. **Upload the guest list** (CSV, Hindi names fine) and mark which tables are warm and which are wheelchair-accessible.
2. **Build seating plan.** Baithak finds a plan that never breaks a hard rule, then makes it as good as it can on the soft goals.
3. **Late RSVP, new feud, cancellation?** Click **Re-plan**. It starts from the current plan and moves as few people as possible, then shows exactly who moved and where.
4. **On the day,** guests scan a QR code at the entrance, type their name and see their table. No app, no login.

| Rule | Type | How it's handled |
|---|---|---|
| No table over capacity | Hard | Never broken |
| Wheelchair users only at accessible tables | Hard | Never broken |
| Keep-apart pairs never share a table | Hard | Never broken |
| Pinned guests stay at their table | Hard | Never broken |
| Families sit together | Soft | Weighted cost |
| Elders at warm tables | Soft | Weighted cost |
| Guest's preferred location | Soft | Weighted cost |
| Re-plan moves as few guests as possible | Soft | Each move costs more than any single soft gain |

If no plan can satisfy every hard rule, Baithak says why in plain words, for example *"8 seats short: 408 guests but only 400 seats"* or *"4 guests must all be kept apart, but there are only 3 tables"*, and keeps the previous plan.

## Screenshots

| Re-plan after a new feud and a late family: 2 guests moved | Building the plan |
|---|---|
| ![Re-plan with moved guests listed](docs/images/replan-moved.png) | ![Solving progress](docs/images/solving.png) |
| **Table layout with live seat checks** | **Guest list: upload, late RSVPs, keep-apart, pins** |
| ![Tables](docs/images/tables.png) | ![Guests](docs/images/guests.png) |
| **QR welcome card for the venue** | **Guest finder on a phone** |
| ![QR card](docs/images/qr.png) | ![Find your table](docs/images/find-mobile.png) |

## Architecture

![Architecture diagram](docs/images/architecture.svg)

| AWS service | What it does in Baithak | Why this choice |
|---|---|---|
| **AWS Amplify Hosting** | Builds and serves the React app from GitHub on every push | Zero-config CI/CD and HTTPS |
| **Amazon Cognito** | Organiser sign-up with an email code, sign-in, password reset | Managed auth; the API trusts its tokens directly |
| **Amazon API Gateway (HTTP API)** | 16 routes; JWT check on organiser routes; rate limit on the public finder | Auth and throttling without code |
| **AWS Lambda: API** | Validates input, checks the event owner, starts jobs | Fast, cheap, no idle cost |
| **AWS Lambda: solver** | Runs one solve or re-plan in the background (1 GB, 20 s budget) | Keeps long work off the request path, so no API timeouts |
| **Amazon DynamoDB** | One table for events, tables, guests, versioned plans and jobs; index by owner | Single-digit-ms reads, pay per request |
| **Amazon S3** | Private bucket for guest CSV uploads via 5-minute presigned URLs; files deleted after a day | Browser uploads straight to S3 |
| **Amazon CloudWatch** | Logs from both Lambdas | Debugging solver runs |
| **AWS SAM / CloudFormation** | The entire backend in [`backend/template.yaml`](backend/template.yaml) | One command to deploy, repeatable |

Everything runs in **ap-southeast-2 (Sydney)** on the **AWS Free Tier**.

### How a solve works

1. `POST /events/{id}/solve` claims the event with a conditional write (one job at a time), stores a job as `running`, invokes the solver Lambda asynchronously and returns a job id at once.
2. The solver reads the event from DynamoDB, builds the plan, and saves it as the next **plan version** in a DynamoDB transaction that succeeds only if nobody saved a plan meanwhile.
3. The app polls `GET /jobs/{id}` and draws the hall map when the job is `done`, or shows the reasons when it is `infeasible`.

## The solver

Code: [`backend/src/solver/engine.py`](backend/src/solver/engine.py)

1. **Pre-checks** catch impossible inputs before searching: seats vs guests, accessible seats vs wheelchair users, pinned-guest conflicts, and a greedy search for groups of guests who must all be apart but outnumber the tables.
2. **Greedy start:** wheelchair users and guests with keep-apart rules go first. Whole families are packed biggest first into the tightest table that fits them (best fit). A family that fits nowhere is seated member by member, pulled toward tables where relatives already sit.
3. **Local search** (simulated annealing with moves and swaps) improves the soft goals. Half the moves target a guest's family table. Cost changes are computed incrementally, so each step is O(1) in the number of guests. A fixed random seed means the same input always gives the same plan.
4. **Re-plan** starts from the previous plan and adds a cost of 10 per moved guest, higher than any single soft gain, so people move only when a rule forces it.

**Results on the sample data** (fictional guests, generated for testing):

| Event | Guests · tables · seats | Time | Elders at cold tables | Late family of 6 added: guests moved |
|---|---|---|---|---|
| Medium | 120 · 16 · 128 | 0.3 s | 0 | 0 |
| Large | 400 · 51 · 408 | 1.6 s | 0 | 0 |

## Edge cases handled

- **Upload:** empty file, missing or unknown columns, Excel's hidden BOM, extra spaces, Hindi names, invalid values (reported with row and column), over 2,000 rows or 1 MB, duplicate names, keep-apart names that are unknown or point at the guest themselves. Nothing is saved unless the whole file is valid.
- **Planning:** more guests than seats; more wheelchair users than accessible seats; a family bigger than any table; a feud inside one family; more elders than warm seats; impossible pins.
- **Jobs:** a double-clicked Solve runs once (409 for the second); a stuck job frees itself after 2 minutes; a crashed solve is marked failed and the old plan stays; two tabs saving at once can't overwrite each other.
- **Privacy:** every event belongs to its organiser's Cognito account; others get 404. The public finder returns only names and table numbers, needs 3+ letters, returns at most 5 matches and is rate-limited.

## Tests

```
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest -q tests          # 55 tests
```

- **Validator:** every upload edge case.
- **Solver:** property test on 60 random events (every plan obeys every hard rule), infeasible inputs, pinned guests, minimal-move re-plan, determinism.
- **API end to end** against a local fake AWS ([moto](https://github.com/getmoto/moto)): full flow, bad input, job conflicts, hall full, new feud, cancellation, other organisers, public finder, S3 upload, login required.
- **Live smoke test** against the deployed API: `scripts/smoke_test.ps1` signs in through Cognito and runs create → import → solve → late RSVP → re-plan → find.

## Run it yourself

**Backend** (needs AWS CLI, SAM CLI, Python 3.11):
```
cd backend
sam build
sam deploy          # stack "baithak" in ap-southeast-2
```

**Frontend** (Node 20+):
```
cd frontend
npm install
npm run dev         # http://localhost:5173
```
The frontend reads the API address from `src/config.ts` (override with `VITE_API_URL`) and the Cognito client id from the API's public `/config` route.

**Guest CSV format:** `name, group, elderly, wheelchair, keep_apart, preferred_location` (optional `guest_id`). `keep_apart` lists names separated by `;`. See [`samples/`](samples/).

## Project structure

```
backend/
  template.yaml          all AWS resources (SAM)
  src/api/app.py         API Lambda: 16 routes
  src/worker/handler.py  solver Lambda
  src/solver/engine.py   seating solver
  src/common/            models, validation, DynamoDB store, late-RSVP merge
  tests/                 55 tests
  scripts/smoke_test.ps1 live end-to-end check
frontend/                React + Vite + TypeScript app
samples/                 fictional guest lists (30, 120, 400) and table layouts
docs/                    step notes, diagram, screenshots
```

## Limitations and next steps

- Families of 5 at tables of 8 can't all sit together: in the 400-guest sample at least 29 of 80 families must split. Baithak splits more than that (58) because it also keeps every elder warm. A smarter packing step (bin packing on family fragments) could close the gap.
- Drag-and-drop editing on the hall map, which would pin the guest and re-plan around them.
- Seating-card PDFs and emailing each guest their table (Amazon SES).
- Hindi interface labels.

## AI tools used

Claude (Anthropic) was used for planning, code generation, tests and documentation. All code was reviewed, run and tested before being committed.

## Sample data

All guest names in `samples/` and in the screenshots are fictional and generated for testing.
