def classify_severity(score):
    """Convert a numeric score from 0 to 100 into a severity label."""
    if not isinstance(score, (int, float)) or not 0 <= score <= 100:
        raise ValueError("score must be between 0 and 100")
    if score < 40:
        return "Low"
    if score < 70:
        return "Medium"
    if score < 90:
        return "High"
    return "Critical"


class AlertMonitor:
    """Subject in the Observer pattern: observers receive every alert."""

    def __init__(self):
        self.observers = []

    def attach(self, observer):
        if observer not in self.observers:
            self.observers.append(observer)

    def detach(self, observer):
        if observer in self.observers:
            self.observers.remove(observer)

    def notify(self, alert):
        for observer in self.observers:
            observer.update(alert)


class ResponderNotifier:
    def __init__(self, messages):
        self.messages = messages

    def update(self, alert):
        self.messages.append(f"Responder notified: alert #{alert['id']} ({alert['severity']})")


class SupervisorNotifier:
    def __init__(self, messages):
        self.messages = messages

    def update(self, alert):
        self.messages.append(f"Supervisor notified: alert #{alert['id']} ({alert['severity']})")
