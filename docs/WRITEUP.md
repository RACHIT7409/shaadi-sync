# Baithak · submission writeup

**Live app:** https://baithak-wo2ydv.amplify.app
**Repository:** https://github.com/RACHIT7409/shaadi-sync
**Demo video:** _add your YouTube link_

## The problem

Winter is wedding season in North India, and the venues are cold. An organiser like Priya, planning a 400-guest wedding in an open-sided tent on a 6 °C night, has to seat the elders near the heaters, put wheelchair users at accessible tables, keep feuding relatives apart and keep families together. She does it by hand. When a family RSVPs at 9 pm the night before, any change can break another rule, so the whole chart gets redone.

## What I built

Baithak is a web app that builds the seating plan in seconds and re-plans while moving as few guests as possible.

- Upload a guest list (CSV, Hindi names supported) and mark warm and wheelchair-accessible tables.
- The solver guarantees four hard rules (capacity, wheelchair access, keep-apart pairs, pinned guests) and optimises soft goals (families together, elders warm, location wishes).
- Late RSVPs, cancellations and new feuds are handled by **Re-plan**, which starts from the current plan and shows exactly who moved.
- When no valid plan exists, it explains why in plain words and keeps the old plan.
- Guests scan a QR code at the venue to find their table, with no login.

**The hard part** is re-planning with minimal disruption. The solver uses a best-fit greedy start for families, then simulated annealing with incremental cost updates, and gives every moved guest a cost higher than any single soft gain. On a 400-guest sample it solves in about 1.6 s with every elder at a warm table, and seats a late family of six without moving anyone.

## Where AWS fits

- **Amplify Hosting** builds and serves the React app on every git push.
- **Cognito** handles organiser sign-up (email code) and sign-in. **API Gateway's JWT authorizer** checks the token on every organiser route; each event belongs to its owner.
- **API Gateway HTTP API + Lambda** run 16 routes. A separate **solver Lambda** is invoked asynchronously, so large plans never hit the API timeout.
- **DynamoDB** stores events, guests, versioned plans and jobs in one table. Conditional writes and a transaction allow one job at a time and stop two saves from overwriting each other.
- **S3** receives guest CSVs through 5-minute presigned upload URLs; uploads expire after a day.
- **CloudWatch** holds the logs. The whole backend is one **AWS SAM** template, deployed to ap-southeast-2 on the Free Tier.

## Quality

55 automated tests: every upload edge case, a property test on 60 random events checking every hard rule, re-plan behaviour, and end-to-end API tests against a local fake AWS. A smoke-test script signs in through Cognito and runs the whole flow against the live API.

## Limitations

Families larger than the free seats at one table must split, and the solver favours warm seats for elders over keeping every family whole. Next: smarter family packing, drag-and-drop pinning on the hall map and seating-card PDFs.

## AI tools used

Claude (Anthropic) for planning, code, tests and documentation. All code was reviewed, run and tested.
