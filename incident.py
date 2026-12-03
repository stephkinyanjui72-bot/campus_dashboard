STATES = ["Detected", "Triaged", "Contained", "Eradicated", "Recovered", "Closed"]


def next_state(current):
    """Return the only allowed next state; Closed has no next state."""
    if current not in STATES or current == STATES[-1]:
        raise ValueError("No next state")
    return STATES[STATES.index(current) + 1]


def change_state(current, target):
    """Reject skipped, repeated, unknown, and backward states."""
    if target != next_state(current):
        raise ValueError("Invalid incident transition")
    return target
