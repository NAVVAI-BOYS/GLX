import os, json, time, csv, io
from flask import Flask, request, jsonify, send_file, Response

app = Flask(__name__)
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
os.makedirs(DATA, exist_ok=True)
LEADS = os.path.join(DATA, "leads.json")
EVENTS = os.path.join(DATA, "events.json")

ADMIN_KEY = os.environ.get("ADMIN_KEY", "")
RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "")
FROM_EMAIL = os.environ.get("FROM_EMAIL", "Navvai <info@navvai.com>")
NOTIFY_EMAIL = os.environ.get("NOTIFY_EMAIL", "info@navvai.com")

def _append(path, obj):
    try:
        rows = []
        if os.path.exists(path):
            with open(path) as f:
                rows = json.load(f)
        rows.append(obj)
        with open(path, "w") as f:
            json.dump(rows, f, indent=1)
    except Exception as e:
        print("store error:", e, flush=True)

def _rows(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return []

def _send_email(to, subject, html):
    """Send via Resend. Returns True on success, False otherwise. Never raises."""
    if not RESEND_API_KEY:
        return False
    try:
        import requests
        r = requests.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {RESEND_API_KEY}", "Content-Type": "application/json"},
            json={"from": FROM_EMAIL, "to": [to], "subject": subject, "html": html},
            timeout=15,
        )
        print("resend:", to, r.status_code, r.text[:200], flush=True)
        return r.status_code in (200, 201)
    except Exception as e:
        print("resend error:", e, flush=True)
        return False

@app.route("/")
def index():
    return send_file(os.path.join(BASE, "index.html"))

@app.route("/api/lead", methods=["POST"])
def lead():
    d = request.get_json(silent=True) or {}
    row = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "first": d.get("first", ""), "last": d.get("last", ""),
        "email": d.get("email", ""), "company": d.get("company", ""),
        "verdict": d.get("verdict", ""), "weakest": d.get("weakest", ""),
        "score": d.get("score", ""), "readiness": d.get("readiness", ""),
        "missed_lo": d.get("missedLo", ""), "missed_hi": d.get("missedHi", ""),
        "goal": d.get("goal", ""),
    }
    _append(LEADS, row)
    print("LEAD:", json.dumps(row), flush=True)
    emailed = False
    report_html = d.get("reportHtml", "")
    if report_html and row["email"]:
        emailed = _send_email(row["email"], "Your GLX Video Growth Check", report_html)
        _send_email(
            NOTIFY_EMAIL,
            f"GLX check lead: {row['first']} {row['last']} ({row['company']}) — {row['verdict']}",
            "<p>New GLX Video Growth Check lead.</p><pre>" + json.dumps(row, indent=1) + "</pre><hr>" + report_html,
        )
    return jsonify({"ok": True, "emailed": emailed})

@app.route("/api/email-report", methods=["POST"])
def email_report():
    d = request.get_json(silent=True) or {}
    to, html = d.get("email", ""), d.get("reportHtml", "")
    if not to or not html:
        return jsonify({"ok": False, "error": "email and reportHtml required"}), 400
    if _send_email(to, "Your GLX Video Growth Check", html):
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "email sending not configured"}), 503

@app.route("/api/event", methods=["POST"])
def event():
    d = request.get_json(silent=True) or {}
    row = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "name": d.get("name", ""), "detail": d.get("detail", "")}
    _append(EVENTS, row)
    print("EVENT:", json.dumps(row), flush=True)
    return jsonify({"ok": True})

def _guard():
    return ADMIN_KEY and request.args.get("key") == ADMIN_KEY

@app.route("/api/leads")
def leads():
    if not _guard():
        return jsonify({"error": "unauthorised"}), 401
    return jsonify(_rows(LEADS))

@app.route("/api/leads.csv")
def leads_csv():
    if not _guard():
        return Response("unauthorised", status=401)
    rows = _rows(LEADS)
    out = io.StringIO()
    cols = ["ts", "first", "last", "email", "company", "verdict", "weakest", "score", "readiness", "missed_lo", "missed_hi", "goal"]
    w = csv.DictWriter(out, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=glx-check-leads.csv"})

@app.route("/api/events")
def events():
    if not _guard():
        return jsonify({"error": "unauthorised"}), 401
    return jsonify(_rows(EVENTS))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
