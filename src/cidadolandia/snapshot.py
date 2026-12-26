from cidadolandia.display import LABELS


def build_snapshot(states):
    return {
        "projects": [
            {"name": name, "state": state.value, "label": LABELS[state]}
            for name, state in states.items()
        ]
    }
