import logging

import pytest
from conftest import EVENTS_DIR, load_event
from fastapi.testclient import TestClient

from cidadolandia.api import create_app
from cidadolandia.config import Config, Project
from cidadolandia.tracker import Tracker

MARCADOR = "MARCADOR-NAO-GRAVAR"
EVENT_NAMES = sorted(path.stem for path in EVENTS_DIR.glob("*.json"))


def test_the_example_events_carry_the_marker_so_this_test_can_detect_leaks():
    with_marker = [
        name for name in EVENT_NAMES if MARCADOR in (EVENTS_DIR / f"{name}.json").read_text()
    ]

    assert {"user_prompt_submit", "pre_tool_use", "permission_request", "stop"} <= set(with_marker)


@pytest.mark.parametrize("registered", [True, False], ids=["pasta cadastrada", "pasta de fora"])
def test_nothing_from_the_events_is_stored_logged_printed_or_answered(
    registered, make_project_dir, clock, caplog, capsys
):
    project_dir = make_project_dir("api").resolve()
    config = Config(projects=(Project("api", project_dir),), port=8765, silence_seconds=300)
    tracker = Tracker(["api"], silence_seconds=300, clock=clock)
    written = []
    app = create_app(config, tracker, write=written.append)
    cwd = str(project_dir if registered else "/pasta/de/fora")
    answers = []

    with caplog.at_level(logging.DEBUG), TestClient(app, base_url="http://127.0.0.1") as client:
        for name in EVENT_NAMES:
            response = client.post("/events", json=load_event(name, cwd=cwd))
            answers.append(response.text)
        invalid = load_event("user_prompt_submit", cwd=cwd)
        del invalid["session_id"]
        answers.append(client.post("/events", json=invalid).text)

    stored = repr(vars(tracker)) + repr(tracker.sessions)
    everything_seen = [*answers, stored, *written, caplog.text, *capsys.readouterr()]
    for text in everything_seen:
        assert MARCADOR not in text
    assert "/caminho/do/transcript.jsonl" not in stored
