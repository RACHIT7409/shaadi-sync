# Demo video script (target 2:50, limit 3:00)

Judges only see this video, so show a real run on the live site and show AWS on screen.

## Before you record

- [ ] Sign in on the live site. Create a fresh event from **Try a 120-guest wedding**, but **don't build the plan yet**.
- [ ] In a second tab, open the AWS Console (Sydney): Lambda function list, the DynamoDB table's **Explore items** view, and the solver's CloudWatch log group.
- [ ] Open `docs/images/architecture.svg` in a third tab.
- [ ] Have your phone ready with the camera app, or a second browser window sized like a phone.
- [ ] Browser zoom 110%, close other tabs, turn off notifications.
- [ ] OBS: Display Capture, 1920×1080, 30 fps, microphone on. Do a 10-second test.

## Script

| Time | On screen | What you say |
|---|---|---|
| 0:00–0:20 | Home page hero | "This is Priya. She's seating 120 guests at her sister's winter wedding, in an open tent on a cold night. Dadi needs to sit by the heaters, two relatives use wheelchairs, and two uncles must never share a table. Today she does this by hand." |
| 0:20–0:35 | The event's **Guests** tab, scroll the list briefly | "She uploads her guest list. Baithak checks every row: Hindi names work, and a bad file is rejected with the exact row and column, so nothing broken is saved." |
| 0:35–1:05 | Click **Build seating plan** → solving screen → hall map | "One click. Wheelchair users go to accessible tables first, feuding guests are kept apart, then families are kept together and elders moved close to the heaters. The glowing tables are by the heaters. Every check is green: every elder is warm, no feud shares a table." Hover a yellow seat, then click a table to open the drawer. |
| 1:05–1:40 | **Guests** tab: add a late RSVP family of 3; keep two guests from the same table apart → **Seating plan** → **Re-plan** | "Now the hard part. It's 9 pm the night before. A family of three confirms, and two cousins at table 1 just had a fight. Re-plan starts from the current plan and moves as few people as possible." Show the toast and the **Who moved** list, then click the **Moved** filter. "Only two guests moved, and Baithak shows exactly who and where." |
| 1:40–1:55 | **Guest QR** tab, then phone: scan, type a name, see the table | "At the venue, guests scan this QR code, type their name and see their table. No app, no login, and it shows nothing private." |
| 1:55–2:35 | Architecture diagram, then the AWS Console tabs | "Here's how it runs on AWS. Amplify hosts the React app. Cognito handles sign-in, and API Gateway checks the token on every request. The API Lambda answers instantly and hands each solve to a separate solver Lambda, so even 400 guests never time out." Show the two Lambda functions. "Plans are versioned in DynamoDB." Show the PLAN items. "Guest lists upload straight to a private S3 bucket. The whole backend is one SAM template." Show a solver log line in CloudWatch. |
| 2:35–2:50 | README on GitHub, scroll to Tests | "55 automated tests cover every upload edge case, check every hard rule on random weddings, and run the whole flow end to end. Baithak: seat every guest before the chai goes cold." |

## After recording

- [ ] Check the length is under 3:00. Trim pauses instead of talking faster.
- [ ] Upload to YouTube as **Unlisted**. Title: "Baithak: winter-wedding seating solver on AWS (Winter Hacks 2026)".
- [ ] Open the link in an incognito window to check it plays signed out.
- [ ] Paste the link into README.md and docs/WRITEUP.md, then commit and push.
