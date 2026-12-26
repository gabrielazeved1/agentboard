import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cidadolandia.api import create_app
from cidadolandia.config import Config, Project
from cidadolandia.tracker import Tracker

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


@pytest.fixture
def api_dir(make_project_dir):
    return make_project_dir("api").resolve()


@pytest.fixture
def tracker(clock):
    return Tracker(["api", "site"], silence_seconds=300, clock=clock)


@pytest.fixture
def config(api_dir, make_project_dir):
    projects = (Project("api", api_dir), Project("site", make_project_dir("site").resolve()))
    return Config(projects=projects, port=8765, silence_seconds=300)


@pytest.fixture
def client(config, tracker):
    app = create_app(config, tracker, write=lambda text: None)
    return TestClient(app, base_url="http://127.0.0.1")


def post_event(client, fixture_name, **overrides):
    return client.post("/events", json=load_event(fixture_name, **overrides))
