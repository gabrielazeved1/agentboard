import getpass
import logging
import re
from pathlib import Path

import pytest
from conftest import EVENTS_DIR, load_event
from fastapi.testclient import TestClient

from agentboard.api import create_app
from agentboard.config import Config, Project
from agentboard.tracker import Tracker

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


@pytest.mark.parametrize("registered", [True, False], ids=["pasta cadastrada", "pasta de fora"])
def test_the_state_and_the_page_never_show_the_marker_or_the_project_folder(
    registered, make_project_dir, clock, caplog, capsys
):
    project_dir = make_project_dir("api").resolve()
    config = Config(projects=(Project("api", project_dir),), port=8765, silence_seconds=300)
    tracker = Tracker(["api"], silence_seconds=300, clock=clock)
    app = create_app(config, tracker, write=lambda text: None)
    cwd = str(project_dir if registered else "/pasta/de/fora")
    paths = [
        "/state",
        "/",
        "/screen.css",
        "/state.js",
        "/watcher.js",
        "/main.js",
        "/colors.js",
        "/terminal.html",
        "/terminals.js",
        "/terminal.js",
        "/terminal-link.js",
        "/access.js",
        "/terminal-socket.js",
        "/terminal-keyboard.js",
        "/terminal.css",
    ]
    answers = []

    with caplog.at_level(logging.DEBUG), TestClient(app, base_url="http://127.0.0.1") as client:
        for name in EVENT_NAMES:
            client.post("/events", json=load_event(name, cwd=cwd))
        for path in paths:
            response = client.get(path)
            answers.append(response.text)
            answers.append(str(response.headers))
        state = client.get("/state").json()

    for text in [*answers, caplog.text, *capsys.readouterr()]:
        assert MARCADOR not in text
        assert str(project_dir) not in text
        assert "/caminho/do/transcript.jsonl" not in text
    assert set(state) == {"projects"}
    for project in state["projects"]:
        assert set(project) == {"name", "state", "label"}


def appears_as_a_word(text, data):
    # o nome do usuário do ci ("runner") aparece dentro de identificadores do xterm.js,
    # como "_runner", e isso não é o nome de ninguém
    pattern = rf"(?<![A-Za-z0-9_]){re.escape(text)}(?![A-Za-z0-9_])"
    return re.search(pattern, data) is not None


def test_a_name_inside_a_code_identifier_is_not_taken_as_the_user_name():
    assert not appears_as_a_word("runner", "this._runner=t;myrunner();runner2")
    assert appears_as_a_word("runner", "/Users/runner/projeto")
    assert appears_as_a_word("runner", "autor: runner")
    assert appears_as_a_word("runner", "runner@maquina")


def test_the_web_files_carry_no_folder_of_the_machine_or_user_name():
    web_dir = Path(__file__).parent.parent / "src" / "agentboard" / "web"
    user = getpass.getuser()
    forbidden = ["/Users/", "/home/", "C:\\Users"]
    if len(user) >= 4:
        forbidden.append(user)
    files = sorted(path for path in web_dir.rglob("*") if path.is_file())

    assert files
    for path in files:
        data = path.read_bytes().decode("utf-8", errors="replace")
        for text in forbidden:
            assert not appears_as_a_word(text, data), f"{text!r} em {path.name}"
