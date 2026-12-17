# Step 6 — Organiser login (Amazon Cognito)

- **Cognito user pool** `baithak-organisers`: sign-in with email, email verified with a 6-digit code,
  passwords of 8+ characters with a number, password reset by email.
- **API Gateway JWT authorizer** checks the Cognito ID token on every organiser route.
  Public routes: `GET /health`, `GET /config`, `GET /find`.
- **Ownership**: every event stores the organiser's Cognito user id (`sub`). Another organiser
  gets 404 for it, and `GET /events` lists only your own events.
- **Web app** talks to Cognito directly over HTTPS (no SDK). It reads the app client id from
  `GET /config`, so nothing needs copying after a deploy. Sessions refresh automatically
  (ID token 60 min, refresh token 30 days); a rejected token signs the user out cleanly.
- Guests never sign in: the QR "find your table" page stays public.

Smoke test against the live API:
`powershell -ExecutionPolicy Bypass -File scripts\smoke_test.ps1 -ApiUrl <ApiUrl> -Email you@example.com`
