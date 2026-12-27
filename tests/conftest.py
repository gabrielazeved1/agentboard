import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from agentboard.api import create_app
from agentboard.config import Config, Project
from agentboard.terminals import TerminalAccess
from agentboard.tmux import Tmux
from agentboard.tracker import Tracker

EVENTS_DIR = Path(__file__).parent / "fixtures" / "events"
FAKE_TMUX = Path(__file__).parent / "fake_tmux.py"
TERMINAL_TOKEN = "token-de-teste-" + "x" * 28
LOCAL_ORIGIN = "http://127.0.0.1:8765"
LOCAL_ORIGINS = frozenset({LOCAL_ORIGIN, "http://localhost:8765"})
ACCESS_COOKIE = "agentboard_access"


# entra como a página: o token só serve aqui, e o cliente guarda o cookie do acesso
def sign_in(client, token=TERMINAL_TOKEN):
    response = client.post(
        "/terminals/login", json={"token": token}, headers={"Origin": LOCAL_ORIGIN}
    )
    assert response.status_code == 200, response.text
    return response


def access_cookie(client):
    return client.cookies.get(ACCESS_COOKIE)


# o cliente de teste não manda o cookie no websocket sozinho (ele usa outro host): vai à mão
def cookie_header(client):
    value = access_cookie(client)
    return {} if value is None else {"cookie": f"{ACCESS_COOKIE}={value}"}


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


class FakeTmuxScenario:
    def __init__(self, path, log_path):
        self.path = path
        self.log_path = log_path

    def update(self, **changes):
        scenario = json.loads(self.path.read_text())
        scenario.update(changes)
        self.path.write_text(json.dumps(scenario))

    def add_session(self, name, path, columns=200, rows=50, status="on"):
        scenario = json.loads(self.path.read_text())
        scenario["sessions"].append(
            {"name": name, "path": str(path), "columns": columns, "rows": rows, "status": status}
        )
        self.update(sessions=scenario["sessions"])

    def update_session(self, name, **changes):
        sessions = json.loads(self.path.read_text())["sessions"]
        for session in sessions:
            if session["name"] == name:
                session.update(changes)
        self.update(sessions=sessions)

    def remove_session(self, name):
        sessions = json.loads(self.path.read_text())["sessions"]
        self.update(sessions=[s for s in sessions if s["name"] != name])

    def entries(self):
        if not self.log_path.exists():
            return []
        return [json.loads(line) for line in self.log_path.read_text().splitlines()]

    def calls(self):
        return [entry for entry in self.entries() if "argv" in entry]

    # o que chegou às sessões, na ordem em que o tmux falso recebeu. com `session`, só o dela
    def typed(self, session=None):
        return [
            bytes.fromhex(entry["hex"]).decode()
            for entry in self.entries()
            if entry.get("event") == "keys" and session in (None, entry["session"])
        ]

    # um item por cliente que o servidor abriu: o que ele pediu, o tamanho que viu e o que recebeu
    def attached(self):
        entries = self.entries()
        clients = []
        for call in self.calls():
            if "attach-session" not in call["argv"]:
                continue
            mine = [entry for entry in entries if entry.get("pid") == call["pid"]]
            sizes = [(e["columns"], e["rows"]) for e in mine if e.get("event") == "size"]
            clients.append(
                {
                    "pid": call["pid"],
                    "argv": call["argv"],
                    "has_tmux_env": call["has_tmux_env"],
                    "size": sizes[0] if sizes else None,
                    "stdin": b"".join(
                        bytes.fromhex(e["hex"]) for e in mine if e.get("event") == "stdin"
                    ),
                    "terminated": any(e.get("event") == "terminated" for e in mine),
                    "ended": any(e.get("event") == "ended" for e in mine),
                }
            )
        return clients


@pytest.fixture
def fake_tmux_scenario(tmp_path, config, api_dir):
    site_dir = config.projects[1].path
    scenario = {
        "version": "tmux 3.4",
        "server": True,
        "attach_output": [
            "olá ação ✓\r\n",
            "\x1b[38;2;255;100;0mlaranja\x1b[0m\r\n",
            "\x1b[5;10H",
            "tamanho {columns}x{rows}\r\n",
        ],
        # o que o tmux 3.8 escreve ao sair porque a sessão acabou (capturado de um cliente real)
        "exit_output": ["\x1b[H\x1b[2J\x1b[?12l\x1b[?1049l\x1b[23;0;0t[exited]\r\n"],
        "sessions": [
            {"name": "api-dev", "path": str(api_dir), "columns": 200, "rows": 50, "status": "on"},
            {
                "name": "api-testes",
                "path": str(api_dir / "src"),
                "columns": 120,
                "rows": 40,
                "status": "on",
            },
            {"name": "site-dev", "path": str(site_dir), "columns": 100, "rows": 30, "status": "on"},
        ],
    }
    path = tmp_path / "cenario.json"
    path.write_text(json.dumps(scenario))
    return FakeTmuxScenario(path, tmp_path / "tmux.log")


# o servidor chama o tmux com ambiente limpo, então os caminhos do cenário ficam dentro do script
@pytest.fixture
def fake_tmux(tmp_path, fake_tmux_scenario):
    executable = tmp_path / "bin" / "tmux"
    executable.parent.mkdir()
    executable.write_text(
        f"#!{sys.executable}\n"
        "import os, runpy\n"
        f"os.environ['FAKE_TMUX_SCENARIO'] = {str(fake_tmux_scenario.path)!r}\n"
        f"os.environ['FAKE_TMUX_LOG'] = {str(fake_tmux_scenario.log_path)!r}\n"
        f"runpy.run_path({str(FAKE_TMUX)!r}, run_name='__main__')\n"
    )
    executable.chmod(0o755)
    return executable


@pytest.fixture
def terminal_access():
    return TerminalAccess(enabled=True, token=TERMINAL_TOKEN, allowed_origins=LOCAL_ORIGINS)


@pytest.fixture
def control_access():
    return TerminalAccess(
        enabled=True, token=TERMINAL_TOKEN, allowed_origins=LOCAL_ORIGINS, control=True
    )


# com a visualização ligada, o cliente já entra. desligada, não há onde entrar
@pytest.fixture
def make_terminal_client(config, tracker):
    def make(access, tmux, signed_in=True, logins=None):
        app = create_app(
            config, tracker, write=lambda text: None, access=access, tmux=tmux, logins=logins
        )
        client = TestClient(app, base_url="http://127.0.0.1")
        if signed_in and access.enabled:
            sign_in(client)
        return client

    return make


@pytest.fixture
def terminal_client(make_terminal_client, terminal_access, fake_tmux):
    return make_terminal_client(terminal_access, Tmux(str(fake_tmux)))


@pytest.fixture
def control_client(make_terminal_client, control_access, fake_tmux):
    return make_terminal_client(control_access, Tmux(str(fake_tmux)))


@pytest.fixture
def signed_out_client(make_terminal_client, terminal_access, fake_tmux):
    return make_terminal_client(terminal_access, Tmux(str(fake_tmux)), signed_in=False)
