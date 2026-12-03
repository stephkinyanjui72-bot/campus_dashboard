import os
from datetime import datetime

from flask import Flask, abort, redirect, render_template, request, session, url_for

import models
from incident import STATES, change_state, next_state
from monitor import AlertMonitor, ResponderNotifier, SupervisorNotifier, classify_severity

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "student-demo"),
    DATABASE=os.environ.get("DATABASE", "campus.db"),
)
USERS = {"analyst": "analyst123", "responder": "responder123", "admin": "admin123"}

# In-memory demo notifications; events, alerts, and incidents use SQLite.
notifications = []
monitor = AlertMonitor()
monitor.attach(ResponderNotifier(notifications))
monitor.attach(SupervisorNotifier(notifications))


def db_path():
    return app.config["DATABASE"]


def fetch(sql, args=()):
    return models.query(db_path(), sql, args)


def run(sql, args=()):
    return models.execute(db_path(), sql, args)


def count_map(rows, keys):
    counts = dict.fromkeys(keys, 0)
    for row in rows:
        counts[row[0]] = row[1]
    return counts


@app.before_request
def setup_database():
    models.init_db(db_path())


@app.route("/")
def home():
    return redirect(url_for("dashboard" if "user" in session else "login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username")
        if USERS.get(username) == request.form.get("password"):
            session.update(user=username, role=username)  # Demo usernames are also roles.
            return redirect(url_for("dashboard"))
        error = "Invalid username or password"
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    alerts = fetch("""SELECT a.*, i.id AS incident_id FROM alerts a
                      LEFT JOIN incidents i ON i.alert_id = a.id ORDER BY a.id DESC""")
    incidents = fetch("""SELECT i.*, a.type FROM incidents i
                         JOIN alerts a ON a.id = i.alert_id ORDER BY i.id DESC""")
    rows = fetch("SELECT state, COUNT(*) FROM incidents GROUP BY state")
    return render_template("dashboard.html", alerts=alerts, incidents=incidents,
                           notifications=list(reversed(notifications)), thresholds=fetch("SELECT * FROM thresholds"),
                           counts=count_map(rows, STATES))


@app.post("/events/load")
def load_events():
    if "user" not in session:
        return redirect(url_for("login"))
    samples = [("failed login", f"192.168.1.{i}") for i in range(1, 7)]
    samples += [("port scan", f"10.0.0.{i}") for i in range(1, 5)]
    for event_type, source_ip in samples:
        run("INSERT INTO events (type, source_ip, time) VALUES (?, ?, ?)",
            (event_type, source_ip, datetime.now().isoformat(timespec="seconds")))

    # Check each type after loading; one alert is created per type above its limit.
    for event_type in {event_type for event_type, _ in samples}:
        count = fetch("SELECT COUNT(*) FROM events WHERE type = ?", (event_type,))[0][0]
        limit = fetch("SELECT event_limit FROM thresholds WHERE type = ?", (event_type,))[0][0]
        if count > limit:
            score = min(100, count * 10)  # Simple demo score based on event count.
            severity = classify_severity(score)
            message = f"{count} {event_type} events exceeded threshold {limit}"
            alert_id = run("INSERT INTO alerts (type, score, severity, message) VALUES (?, ?, ?, ?)",
                           (event_type, score, severity, message))
            monitor.notify({"id": alert_id, "severity": severity})
    return redirect(url_for("dashboard"))


@app.post("/thresholds")
def set_threshold():
    if session.get("role") != "admin":
        abort(403)
    event_type = request.form["type"]
    limit = int(request.form["limit"])
    if limit < 0:
        abort(400, "Threshold cannot be negative")
    run("INSERT INTO thresholds (type, event_limit) VALUES (?, ?) ON CONFLICT(type) DO UPDATE SET event_limit = excluded.event_limit",
        (event_type, limit))
    return redirect(url_for("dashboard"))


@app.post("/alerts/<int:alert_id>/incident")
def create_incident(alert_id):
    if session.get("role") != "analyst":
        abort(403)
    alerts = fetch("SELECT * FROM alerts WHERE id = ?", (alert_id,))
    if not alerts:
        abort(404)
    existing = fetch("SELECT id FROM incidents WHERE alert_id = ?", (alert_id,))
    if existing:
        return redirect(url_for("incident_detail", incident_id=existing[0][0]))
    incident_id = run("INSERT INTO incidents (alert_id, severity, state) VALUES (?, ?, 'Detected')",
                      (alert_id, alerts[0]["severity"]))
    run("INSERT INTO history (incident_id, state) VALUES (?, 'Detected')", (incident_id,))
    return redirect(url_for("incident_detail", incident_id=incident_id))


@app.route("/incidents/<int:incident_id>")
def incident_detail(incident_id):
    if "user" not in session:
        return redirect(url_for("login"))
    rows = fetch("""SELECT i.*, a.type FROM incidents i JOIN alerts a ON a.id = i.alert_id
                    WHERE i.id = ?""", (incident_id,))
    if not rows:
        abort(404)
    incident = rows[0]
    following = next_state(incident["state"]) if incident["state"] != "Closed" else None
    history = fetch("SELECT * FROM history WHERE incident_id = ? ORDER BY id", (incident_id,))
    return render_template("incident.html", incident=incident, history=history, following=following, states=STATES)


@app.post("/incidents/<int:incident_id>/next")
def advance_incident(incident_id):
    if session.get("role") != "analyst":
        abort(403)
    rows = fetch("SELECT state FROM incidents WHERE id = ?", (incident_id,))
    if not rows:
        abort(404)
    try:
        target = change_state(rows[0][0], request.form.get("next"))
    except ValueError as error:
        abort(400, str(error))
    run("UPDATE incidents SET state = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (target, incident_id))
    run("INSERT INTO history (incident_id, state) VALUES (?, ?)", (incident_id, target))
    return redirect(url_for("incident_detail", incident_id=incident_id))


@app.route("/report")
def report():
    if "user" not in session:
        return redirect(url_for("login"))
    states = count_map(fetch("SELECT state, COUNT(*) FROM incidents GROUP BY state"), STATES)
    severities = count_map(fetch("SELECT severity, COUNT(*) FROM incidents GROUP BY severity"),
                           ["Low", "Medium", "High", "Critical"])
    return render_template("report.html", states=states, severities=severities)


if __name__ == "__main__":
    app.run(debug=True)
