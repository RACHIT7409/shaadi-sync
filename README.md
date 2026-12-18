# 🌼 Baithak — Winter Wedding Seating Solver

<p align="center">
  <img src="https://img.shields.io/badge/Frontend-React%2018-61DAFB?logo=react&logoColor=black" alt="React 18">
  <img src="https://img.shields.io/badge/Language-TypeScript-3178C6?logo=typescript&logoColor=white" alt="TypeScript">
  <img src="https://img.shields.io/badge/Backend-Python%203.11-3776AB?logo=python&logoColor=white" alt="Python 3.11">
  <img src="https://img.shields.io/badge/Cloud-AWS-FF9900?logo=amazonwebservices&logoColor=white" alt="AWS">
  <img src="https://img.shields.io/badge/Algorithm-Constraint%20Optimization-7C3AED" alt="Constraint optimization">
  <img src="https://img.shields.io/badge/Backend%20Tests-55%20Passed-228B22" alt="55 backend tests passed during development">
</p>

<p align="center">
  A serverless wedding seating optimization platform that helps organisers build constraint-aware seating plans, keep families together, accommodate accessibility needs, and handle last-minute RSVPs.
</p>

<p align="center">
  <strong>Seat 400 guests at a winter wedding in seconds — and accommodate a late-arriving family while moving as few guests as possible.</strong>
</p>

<p align="center">
  Built for <strong>WeMakeDevs × AWS Winter Hacks 2026</strong>.
</p>

---

# 🌐 Live Demo

| Resource | Link |
| --- | --- |
| Live application | [Open Baithak](https://baithak-wo2ydv.amplify.app) |
| Backend API health | [Check API health](https://6y9bzy0710.execute-api.ap-southeast-2.amazonaws.com/health) |
| GitHub repository | [RACHIT7409/shaadi-sync](https://github.com/RACHIT7409/shaadi-sync) |
| Demo video | Coming soon — YouTube link to be added before submission |

---

# 📸 Screenshots

The latest Baithak UI uses real wedding photography and a consistent indigo-and-marigold visual design.

## 🏠 Home Page

The redesigned landing page introduces the seating planner and offers ready-made sample weddings.

<p align="center">
  <img src="docs/images/home.png" width="90%" alt="Baithak landing page with wedding photography and sample wedding buttons">
</p>

---

## 🔐 Organiser Sign-in

Organisers sign in to access their private events. Guests can use the public table finder without an account.

<p align="center">
  <img src="docs/images/signin.png" width="90%" alt="Cognito sign-in page with wedding banquet photography">
</p>

---

## 📋 Event Creation and Dashboard

Create an event, configure tables and seating capacity, or reopen an existing event.

<p align="center">
  <img src="docs/images/event-setup.png" width="90%" alt="Event creation controls, table preview and saved events">
</p>

---

## 🪑 Build Seating Plan

Start the solver once the guest list and table layout are ready.

<p align="center">
  <img src="docs/images/build-plan.png" width="90%" alt="Wedding hall photograph and the build seating plan action">
</p>

---

## ⚙️ Seating Plan Generation

A progress screen appears while the solver builds the plan.

<p align="center">
  <img src="docs/images/solving.png" width="90%" alt="Seating plan generation progress showing constraint and preference checks">
</p>

---

## 🗺️ Interactive Seating Plan

Explore the hall map, inspect guest seats and view constraint checks, filters and plan export controls.

<p align="center">
  <img src="docs/images/plan.png" width="90%" alt="Interactive seating map with glowing warm tables and a guest seat tooltip">
</p>

---

## 👥 Guest Management

Import guest lists, add late RSVPs and specify guest needs and keep-apart preferences.

<p align="center">
  <img src="docs/images/guests.png" width="90%" alt="Updated guest management page with family photography, CSV upload and late RSVP form">
</p>

---

## 🏛️ Table Configuration

Configure table capacity, warmth, accessibility and location with live seat checks.

<p align="center">
  <img src="docs/images/tables.png" width="90%" alt="Table configuration page with wedding table photography and capacity indicators">
</p>

---

## 📱 Guest QR Code

Share or print the event QR code so guests can find their assigned table without signing in.

<p align="center">
  <img src="docs/images/qr.png" width="90%" alt="Wedding entrance photograph and downloadable QR welcome card">
</p>

---

> All screenshots show the updated application using fictional sample events. Organiser email addresses have been hidden where visible.

---

# 🎯 Problem Statement

Winter weddings in North India often take place in open-sided venues where temperature, accessibility and family preferences make manual seating allocation difficult.

Consider Priya, organising her sister's January wedding in Lucknow:

* **400 guests and 51 round tables** in an open-sided shamiana on a **6 °C night**.
* Elderly relatives need warm seats near heaters.
* Wheelchair users need accessible tables.
* Guests with interpersonal conflicts must be seated apart.
* Families prefer to sit together.
* At 9 pm the night before the wedding, a family of six confirms its attendance.

A single spreadsheet change can force the organiser to rethink many assignments. Baithak automates the seating process and provides a way to re-plan with minimal disruption.

---

# ✨ Features

### 📂 Guest List Upload and Validation

Upload CSV guest lists with support for Hindi names, family groups, accessibility needs, keep-apart constraints and location preferences. Invalid data is reported with row and column details before it is saved.

### 🧠 Constraint-Based Seating Optimization

Generate seating plans using a Python solver that checks hard constraints and improves soft preferences through greedy allocation and local search.

### ♿ Accessibility-Aware Seating

Wheelchair users are seated only at tables marked as accessible. Accessible-seat shortages are detected before planning.

### 🔥 Winter-Aware Table Assignment

Warm tables near heaters are prioritized for elderly guests. The hall map visually distinguishes warm and cold tables.

### 👨‍👩‍👧‍👦 Family Grouping and Conflict Management

The solver aims to keep families together, while ensuring guests with keep-apart rules never share a table in an accepted plan.

### 📌 Pinned Guests

Organisers can assign particular guests to fixed tables and preserve these assignments during planning.

### 🔄 Late RSVP and Minimum-Movement Re-planning

Add or cancel guests, update conflicts, then re-plan from the existing seating arrangement. Baithak penalizes unnecessary moves and reports who moved, without claiming a globally optimal minimum.

### 🗺️ Interactive Hall Map

Explore the seating layout, search for guests, hover over seats, filter by guest needs, inspect individual tables and export or print seating plans.

### 📊 Plan Feedback and Infeasible Inputs

See seating statistics, unmet preferences, capacity warnings and explanations when a valid plan cannot be found. The previous valid plan remains available if a re-plan fails.

### 📱 Public QR-Based Guest Finder

Guests scan a QR code at the wedding venue, search their names and find their tables without needing an account.

### 🔐 Organiser Authentication

Amazon Cognito supports sign-up, email verification, sign-in and password reset. Organiser routes require authentication, and event operations check event ownership.

---

# 🛠️ Tech Stack

## Frontend

<p>
  <img src="https://skillicons.dev/icons?i=react,typescript,vite,css" alt="React, TypeScript, Vite and CSS">
</p>

* React 18
* TypeScript
* Vite 7
* Responsive CSS
* QRCode
* Hind and Rozha One fonts

---

## Backend

<p>
  <img src="https://skillicons.dev/icons?i=python,aws" alt="Python and AWS">
</p>

* Python 3.11
* AWS Lambda
* Amazon API Gateway (HTTP API)
* Amazon DynamoDB
* Amazon S3
* Amazon Cognito
* Boto3
* Constraint-based optimization using greedy best-fit allocation and simulated annealing

---

## Testing and Deployment

<p>
  <img src="https://skillicons.dev/icons?i=aws,github,git" alt="AWS, GitHub and Git">
</p>

* Frontend hosting → AWS Amplify
* Backend deployment → AWS SAM / CloudFormation
* Monitoring → Amazon CloudWatch
* Automated tests → pytest and Moto
* Version control → Git and GitHub
* AWS region → Asia Pacific (Sydney), `ap-southeast-2`

---

# 👥 User Roles

| Role | Access |
| --- | --- |
| Organiser | Create events, import guests, configure tables, manage RSVPs and constraints, build and re-plan seating, export plans, create guest QR links |
| Guest | Scan the event QR code, search by name and view the assigned table; no login required |

---

# 📋 Seating Constraints

## Hard Rules

These constraints must all be satisfied by an accepted seating plan.

| Rule | Requirement |
| --- | --- |
| Table capacity | No table exceeds its available seats |
| Wheelchair access | Wheelchair users sit only at accessible tables |
| Keep-apart guests | Conflicting guests never share a table |
| Pinned seats | Guests pinned to a table remain at that table |

## Soft Goals

The solver balances these goals using a weighted cost function.

| Goal | Objective |
| --- | --- |
| Family grouping | Minimize split families |
| Warm seating | Minimize elderly guests at cold tables |
| Location preference | Minimize unmet seating preferences |
| Re-planning | Minimize unnecessary guest moves |

If a valid arrangement cannot be found, Baithak reports reasons and preserves the previous valid plan.

Example: `8 seats short: 408 guests but only 400 seats`.

---

# 🔄 System Flow

## Organiser Seating Workflow

```text
Organiser Signs In
        ↓
Creates Wedding Event
        ↓
Configures Tables and Capacity
        ↓
Uploads and Validates Guest CSV
        ↓
Sets Accessibility, Warm Tables and Keep-Apart Rules
        ↓
Builds Seating Plan
        ↓
Solver Checks Hard Constraints and Optimizes Preferences
        ↓
Interactive Hall Map and Plan Statistics
        ↓
Export / Print Seating Plan or Share Guest QR
```

---

## Late RSVP and Re-planning Workflow

```text
Existing Seating Plan
        ↓
New Guest / Cancellation / Updated Keep-Apart Rule
        ↓
Organiser Selects Re-plan
        ↓
Solver Starts From Previous Assignments
        ↓
Valid New Plan Found?
     ├─ Yes → Save New Plan Version and Show Moved Guests
     └─ No  → Explain the Issue and Retain Previous Plan
```

---

## Guest QR Workflow

```text
Guest Arrives at the Venue
        ↓
Scans Wedding QR Code
        ↓
Opens Public Guest Finder
        ↓
Enters Name or Surname
        ↓
Receives Assigned Table Number
```

---

# 🏗️ System Architecture

<p align="center">
  <img src="docs/images/architecture.svg" width="100%" alt="Baithak AWS serverless architecture">
</p>

## AWS Services

| AWS Service | Purpose |
| --- | --- |
| AWS Amplify Hosting | Builds and hosts the React frontend from GitHub |
| Amazon Cognito | Sign-up, email verification, authentication and password reset |
| Amazon API Gateway | 16 HTTP API routes, JWT authorization and rate limiting |
| AWS Lambda — API | Validates requests, checks ownership and starts background jobs |
| AWS Lambda — Solver | Processes seating optimization and re-planning asynchronously (1 GB memory; 20-second solver budget) |
| Amazon DynamoDB | Stores events, guests, tables, jobs and versioned seating plans; includes an owner index |
| Amazon S3 | Private CSV upload storage with five-minute presigned URLs and one-day expiration |
| Amazon CloudWatch | Logs and operational monitoring for the Lambda functions |
| AWS SAM / CloudFormation | Repeatable infrastructure deployment using [backend/template.yaml](backend/template.yaml) |

## Asynchronous Solver Execution

1. The frontend sends `POST /events/{event_id}/solve`.
2. The API claims the event with a conditional DynamoDB write, creates a running job and invokes the solver Lambda asynchronously.
3. The worker reads the event, generates an arrangement and saves the next plan version using a conditional transaction.
4. The frontend polls `GET /events/{event_id}/jobs/{job_id}`.
5. On success, it displays the new hall map. On failure, it shows the reason and retains the last valid plan.

The asynchronous design keeps optimization work off the API request path and avoids waiting for the solver inside an HTTP request.

---

# 🧮 Seating Optimization Algorithm

**Implementation:** [backend/src/solver/engine.py](backend/src/solver/engine.py)

## 1. Pre-checks

Detect obvious infeasibility before searching:

* Insufficient total or accessible seats.
* Conflicting pinned assignments.
* Groups of mutually incompatible guests that cannot fit across the available tables.

## 2. Greedy Initial Allocation

* Prioritize wheelchair users and guests with keep-apart constraints.
* Try to pack larger families together using best-fit placement.
* If a family cannot fit at a single table, place members individually, favoring tables with relatives where possible.

## 3. Local Search

* Apply valid moves and swaps to improve the weighted soft-goal score.
* Use simulated annealing to explore alternative layouts.
* Use incremental cost calculations and a fixed random seed for repeatable runs under comparable conditions.

## 4. Re-plan Optimization

Start from the previous seating plan and apply an additional **cost of 10 per moved guest**, making unnecessary moves less attractive than any single soft-goal improvement.

> This is a heuristic optimization solver. It validates accepted plans against hard constraints but does not prove global optimality or guarantee finding a feasible solution for every possible input.

---

# 📈 Performance Results

Recorded sample benchmarks from project development, using fictional guest lists:

| Metric | Medium Event | Large Event |
| --- | ---: | ---: |
| Guests | 120 | 400 |
| Tables | 16 | 51 |
| Available seats | 128 | 408 |
| Solve time | 0.3 s | 1.6 s |
| Elderly guests at cold tables | 0 | 0 |
| Existing guests moved after adding a family of 6 | 0 | 0 |

These are observed sample results, not universal performance guarantees. Runtime and re-plan outcomes depend on the event constraints, inputs and execution environment.

---

# 🛡️ Validation, Reliability and Privacy

### CSV Validation

Handles empty files, missing and unknown columns, Excel BOM characters, extra spaces, Hindi names, invalid values, duplicate names, unknown and self-referencing keep-apart names, and ambiguous references. Uploads are limited to 2,000 rows or 1 MB.

### Concurrency and Fault Handling

* A conditional write prevents multiple simultaneous solves on one event.
* A stale job can be reclaimed after two minutes.
* Versioned plans and conditional transactions prevent concurrent solves from overwriting newer plans.
* Failed or infeasible solves do not replace the previous valid plan.

### Privacy and Authentication

* Cognito tokens protect organiser requests.
* Events are associated with their owner's account.
* Unauthorised event access returns `404`.
* Uploads use a private S3 bucket and short-lived presigned upload URLs.
* Public table lookup returns only matching guest names and table numbers, requires at least three letters, limits results to five and is rate-limited.

The public finder is intentionally accessible via the event link, so only publish guest information with appropriate consent.

---

# 📂 Project Structure

```text
shaadi-sync/
│
├── backend/
│   ├── template.yaml
│   ├── samconfig.toml
│   ├── requirements-dev.txt
│   │
│   ├── src/
│   │   ├── api/
│   │   │   └── app.py
│   │   ├── worker/
│   │   │   └── handler.py
│   │   ├── solver/
│   │   │   └── engine.py
│   │   ├── common/
│   │   │   ├── models.py
│   │   │   ├── validation.py
│   │   │   ├── store.py
│   │   │   └── guests.py
│   │   └── requirements.txt
│   │
│   ├── tests/
│   │   ├── test_api.py
│   │   ├── test_solver.py
│   │   └── test_validation.py
│   └── scripts/
│       └── smoke_test.ps1
│
├── frontend/
│   ├── public/
│   │   └── images/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   │   ├── Home.tsx
│   │   │   ├── EventPage.tsx
│   │   │   ├── GuestsTab.tsx
│   │   │   ├── TablesTab.tsx
│   │   │   ├── PlanTab.tsx
│   │   │   ├── ShareTab.tsx
│   │   │   └── FindPage.tsx
│   │   ├── api.ts
│   │   ├── auth.ts
│   │   ├── config.ts
│   │   ├── router.ts
│   │   ├── types.ts
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── styles.css
│   ├── index.html
│   └── package.json
│
├── samples/
│   ├── guests_30.csv
│   ├── guests_120.csv
│   ├── guests_400.csv
│   ├── tables_30.json
│   ├── tables_120.json
│   └── tables_400.json
│
├── docs/
│   ├── images/
│   │   └── architecture.svg
│   ├── DEMO_SCRIPT.md
│   ├── WRITEUP.md
│   └── IMAGE_CREDITS.md
│
├── amplify.yml
└── README.md
```

---

# ⚙️ Installation & Setup

## Prerequisites

* Git
* Python 3.11
* AWS CLI configured with authorised credentials
* AWS SAM CLI
* Node.js 22 LTS (matching the Amplify build configuration)

---

## 1️⃣ Clone the Repository

```bash
git clone https://github.com/RACHIT7409/shaadi-sync.git
cd shaadi-sync
```

---

## 2️⃣ Backend Setup and Deployment

From the repository root:

```bash
cd backend
sam validate --region ap-southeast-2
sam build
sam deploy
```

The deployment configuration is stored in [backend/samconfig.toml](backend/samconfig.toml), which uses the `baithak` stack and Sydney region. The deployment creates the AWS backend resources; use your own authorised AWS account and monitor usage and billing.

Copy the API URL from the CloudFormation outputs. Never commit AWS credentials.

---

## 3️⃣ Frontend Setup

From the repository root:

```bash
cd frontend
npm ci
```

For your own backend, create a `.env.local` file in the frontend directory:

```env
VITE_API_URL=https://your-api-id.execute-api.ap-southeast-2.amazonaws.com
```

The URL defaults to the deployed demo backend when no override is supplied. Cognito client configuration is fetched from the API's public `/config` route.

### Run the Frontend

```bash
npm run dev
```

Open:

```text
http://localhost:5173
```

### Production Build

```bash
npm run build
```

---

# 📄 Guest CSV Format

Required columns:

```csv
name,group,elderly,wheelchair,keep_apart,preferred_location
Kamla Devi,Verma family,true,false,,indoor
Amit Sharma,Sharma family,false,false,,near_stage
```

The `guest_id` column is optional. Use a semicolon to separate multiple names in `keep_apart`.

Sample guest lists and matching table layouts for **30, 120 and 400 guests** are available in [samples/](samples/).

---

# 🚀 Deployment

## Backend Deployment on AWS

1. Configure AWS CLI credentials.
2. Validate all infrastructure definitions with SAM.
3. Build the Lambda functions using `sam build`.
4. Deploy with `sam deploy`.
5. Confirm the CloudFormation deployment succeeds.
6. Check the `/health` endpoint and test the API.

## Frontend Deployment on AWS Amplify

1. Connect the GitHub repository to AWS Amplify Hosting.
2. Select the `main` branch and the `frontend` root directory.
3. Use the repository's [amplify.yml](amplify.yml) build configuration (Node.js 22, `npm ci`, `npm run build`).
4. Set `VITE_API_URL` if deploying against a different backend.
5. Deploy the application and open its HTTPS URL.

Subsequent pushes to the connected branch trigger Amplify frontend builds. Backend infrastructure or Lambda changes require a separate SAM deployment.

---

# 🧪 Testing

## Automated Backend Tests

```bash
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest -q tests
```

**55 backend tests passed during development**, covering:

* CSV validation and malformed input.
* All hard seating constraints and pinned guests.
* Randomized plans, infeasible events and deterministic behavior.
* Re-planning, guest cancellation and new keep-apart rules.
* API authentication, event ownership, job conflicts and private uploads.
* API integration against local mock AWS services using [Moto](https://github.com/getmoto/moto).

## Live API Smoke Test (PowerShell)

Run from the backend folder using an organiser account registered in the application:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\smoke_test.ps1 -ApiUrl https://6y9bzy0710.execute-api.ap-southeast-2.amazonaws.com -Email you@example.com
```

The script requests the password interactively and exercises event creation, CSV import, solve, late RSVP, re-plan and public table lookup.

## Manual Testing Flow

```text
1. Sign up and verify the organiser's email.
2. Sign in and create a 120-guest sample event.
3. Build a seating plan and inspect every hard-rule check.
4. Search for a guest and inspect a table on the hall map.
5. Add a fictional late RSVP and re-plan.
6. Add a keep-apart constraint and verify the updated seating.
7. Download the plan as CSV.
8. Scan the guest QR code from a phone or incognito window.
9. Search by full guest name and verify the table number.
10. Sign in with another organiser and verify event isolation.
11. Repeat with the 400-guest sample.
```

---

# 📌 Limitations

* The solver uses heuristics, not an exact global optimization method.
* Families of five cannot all fit intact at eight-seat tables: the 400-guest sample requires at least 29 of 80 families to split. The recorded plan splits 58 while satisfying all elder-warmth preferences.
* Location and family grouping are soft preferences and can remain unmet.
* The public lookup is name-based and does not authenticate individual guests.

---

# 🚀 Future Improvements

* More advanced family-fragment bin packing.
* Drag-and-drop guest reassignment with constraint validation.
* Printable seating-card PDFs.
* Email invitations and table assignments using Amazon SES.
* Hindi-language interface labels.

---

# 🤖 AI Tools Used

* **Claude (Anthropic):** planning, code generation, tests and documentation.
* **ChatGPT (OpenAI):** photo selection and integration, responsive image-layout changes, troubleshooting and README formatting.

The project was developed and tested iteratively. The photo update passed the production build; the final live UI and full submission flow should be verified before the hackathon submission.

---

# 🖼️ Photo Credits and Sample Data

Wedding photographs come from Pexels. See [docs/IMAGE_CREDITS.md](docs/IMAGE_CREDITS.md) for photographer credits, image sources and license details.

All guest names in sample CSVs and documented screenshots are fictional and generated for testing. Stock photography is illustrative and does not depict actual Baithak event data or imply endorsement.

---

# 🤝 Contributing

1. Fork the repository.
2. Create a new branch.

```bash
git checkout -b feature-name
```

3. Make and test your changes.
4. Commit and push your branch.

```bash
git add .
git commit -m "Describe your changes"
git push origin feature-name
```

5. Open a pull request.

---

# 📜 License

No project-wide open-source license file is currently specified in the repository. See [docs/IMAGE_CREDITS.md](docs/IMAGE_CREDITS.md) for the separate licenses applicable to the wedding photography.

---

# 👨‍💻 Author

**Rachit Chawla**

B.Tech — Electronics and Communication Engineering,  
The LNM Institute of Information Technology (LNMIIT), Jaipur

GitHub: [RACHIT7409](https://github.com/RACHIT7409)

---

# ⭐ Support

If you find Baithak useful, consider giving the repository a ⭐ on [GitHub](https://github.com/RACHIT7409/shaadi-sync).

<p align="center">
  Built for warmer weddings, happier guests and less last-minute seating stress.
</p>
