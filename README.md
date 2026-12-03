# Campus Network Intrusion Alert and Incident Response Dashboard

A small Flask + SQLite student demo using session login, alert thresholds, the Observer pattern, and ordered incident response states.

## Run (3 commands)

```sh
python -m pip install flask pytest
python -m pytest
python app.py
```

Open http://127.0.0.1:5000.

## Demo logins

| Username | Password |
|---|---|
| analyst | analyst123 |
| responder | responder123 |
| admin | admin123 |

## 4-step demo

1. Log in as **analyst** and click **Load sample events**.
2. See alerts fire: six failed logins exceed the default limit of five (an **admin** can change thresholds).
3. Read the **Responder** and **Supervisor** messages under Notifications.
4. Click **Create incident** on an alert, then **Next state** repeatedly to move from Detected → Triaged → Contained → Eradicated → Recovered → Closed.

## Deploy via GitHub (Render)

1. Push this repository to GitHub.
2. In [Render](https://render.com), click **New + → Blueprint** (or **Web Service**) and connect your GitHub repository (`render.yaml` and `Procfile` are preconfigured).
3. Render installs `requirements.txt` and starts the app with `gunicorn app:app`.
