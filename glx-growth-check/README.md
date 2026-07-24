# GLX Video Growth Check — deploy bundle

Flask web service on the standard Navvai AUDIT-LITE skeleton. Serves the check, captures leads, logs funnel events, and emails the full report via Resend once configured. The frontend fails silent: if the backend is unreachable the check still runs end to end and the email button falls back to a mail draft.

## Files

- app.py — Flask backend (index, /api/lead, /api/email-report, /api/event, admin endpoints)
- index.html — the full app (server wired: lead capture, events, real email with fallback)
- requirements.txt — flask, gunicorn, requests
- data/ — created at runtime for leads.json and events.json

## Deploy to Render (standard pattern)

1. Push this folder to GitHub under NAVVAI-BOYS, e.g. repo GLX-GROWTH-CHECK with the files in a glx-growth-check/ subfolder
2. Render → New → Web Service → connect the repo
3. Settings:
   - Root Directory: glx-growth-check (only if you used the subfolder)
   - Runtime: Python 3 (never Docker)
   - Build Command: pip install -r requirements.txt
   - Start Command: gunicorn app:app
4. Environment variables:
   - ADMIN_KEY — any long random string (protects the lead and event endpoints)
   - ANTHROPIC_API_KEY — reserved slot per the standing pattern; this build has no AI endpoints so the value is unused
   - RESEND_API_KEY — optional until email is wanted; without it the app still works and the email button falls back to a mail draft
   - FROM_EMAIL — optional, defaults to Navvai <info@navvai.com> (domain must be verified in Resend)
   - NOTIFY_EMAIL — optional, defaults to info@navvai.com; switch to a GLX address if handed over
5. Deploy. The service URL is the live link.

## Email behaviour

With RESEND_API_KEY set: unlocking the gate emails the full report to the prospect and a notification copy (lead details plus report) to NOTIFY_EMAIL. The Email me this report button resends and shows Sent. Without the key: no sending is attempted, the button opens a mail draft, and nothing on screen claims otherwise.

## Leads and analytics

- GET /api/leads?key=ADMIN_KEY — leads as JSON
- GET /api/leads.csv?key=ADMIN_KEY — spreadsheet download (date, name, email, company, verdict, weakest pillar, score, readiness, missed revenue range, goal)
- GET /api/events?key=ADMIN_KEY — funnel events (check_started, gate_viewed, report_unlocked)
- Every lead and event also prints to Render logs, so nothing is lost if the disk resets

## Known limits (same as AUDIT-LITE)

- data/ is ephemeral on Render's free tier; the log line is the backup. Persistent storage and rate limiting are still the standing to-do.
- The DEMO PREVIEW ribbon is still on. To remove it once GLX signs, delete the single line: <div class="demo-ribbon">DEMO PREVIEW</div>
