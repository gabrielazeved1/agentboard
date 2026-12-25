import json
from pathlib import Path

import pytest

EVENTS_DIR = Path(__file__).parent / "fixtures" / "events"


def load_event(name, **overrides):
    event = json.loads((EVENTS_DIR / f"{name}.json").read_text())
    return {**event, **overrides}


class FakeClock:
    def __init__(self, start=1000.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def make_project_dir(tmp_path):
    def make(name):
        path = tmp_path / "projetos" / name
        path.mkdir(parents=True)
        return path

    return make
