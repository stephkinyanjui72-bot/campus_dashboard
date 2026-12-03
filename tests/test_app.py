import pytest

from incident import change_state
from monitor import AlertMonitor, classify_severity


@pytest.mark.parametrize("score, expected", [
    (0, "Low"), (39, "Low"), (40, "Medium"), (69, "Medium"),
    (70, "High"), (89, "High"), (90, "Critical"), (100, "Critical"),
])
def test_classify_severity(score, expected):
    assert classify_severity(score) == expected


@pytest.mark.parametrize("score", [-1, 101])
def test_invalid_severity(score):
    with pytest.raises(ValueError):
        classify_severity(score)


def test_incident_transitions():
    assert change_state("Detected", "Triaged") == "Triaged"
    with pytest.raises(ValueError):
        change_state("Detected", "Contained")


def test_monitor_notifies_all_observers():
    class Observer:
        def __init__(self):
            self.alerts = []

        def update(self, alert):
            self.alerts.append(alert)

    monitor, first, second = AlertMonitor(), Observer(), Observer()
    monitor.attach(first)
    monitor.attach(second)
    alert = {"id": 1, "severity": "High"}
    monitor.notify(alert)
    assert first.alerts == [alert]
    assert second.alerts == [alert]


def test_ui_routes_render_end_to_end(tmp_path):
    import app as campus_app

    orig_db = campus_app.app.config["DATABASE"]
    orig_testing = campus_app.app.config.get("TESTING", False)
    db_file = tmp_path / "test_campus.db"
    campus_app.app.config.update(TESTING=True, DATABASE=str(db_file))
    campus_app.notifications.clear()

    try:
        with campus_app.app.test_client() as client:
            assert client.get("/login").status_code == 200
            assert client.get("/static/style.css").status_code == 200

            res = client.post("/login", data={"username": "analyst", "password": "analyst123"}, follow_redirects=True)
            assert res.status_code == 200
            assert b"CampusNet SOC" in res.data

            res = client.post("/events/load", follow_redirects=True)
            assert res.status_code == 200
            assert b"failed login" in res.data

            res = client.post("/alerts/1/incident", follow_redirects=True)
            assert res.status_code == 200
            assert b"Response Lifecycle Progress" in res.data

            res = client.post("/incidents/1/next", data={"next": "Triaged"}, follow_redirects=True)
            assert res.status_code == 200
            assert b"Triaged" in res.data

            res = client.get("/report")
            assert res.status_code == 200
            assert b"Incident Distribution Report" in res.data

            client.get("/logout")
            res = client.post("/login", data={"username": "admin", "password": "admin123"}, follow_redirects=True)
            assert res.status_code == 200
            assert b"Save" in res.data
    finally:
        campus_app.app.config.update(TESTING=orig_testing, DATABASE=orig_db)
        campus_app.notifications.clear()
