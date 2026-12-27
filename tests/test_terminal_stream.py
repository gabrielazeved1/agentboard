import asyncio
import json
import os
import signal
import subprocess
import time
from pathlib import Path

import anyio
import pytest
from conftest import ACCESS_COOKIE, TERMINAL_TOKEN, cookie_header, sign_in
from fastapi import FastAPI
from fastapi.testclient import TestClient

from agentboard.terminal_api import add_terminal_routes, stop_tasks
from agentboard.tmux import Tmux

ORIGIN = "http://127.0.0.1:8765"
# o cliente de teste manda "testserver" como host nos websockets, e o filtro de host o recusaria
LOCAL_HEADERS = {"origin": ORIGIN, "host": "127.0.0.1"}
ATTACH_ARGUMENTS = ["-u", "-T", "256,RGB", "attach-session", "-r", "-f", "ignore-size", "-t"]
TEXT_BEFORE_COLOR = "olá ação ✓".encode()
COLOR = b"\x1b[38;2;255;100;0m"
CURSOR = b"\x1b[5;10H"
TIME_LIMIT_SECONDS = 10


# o cliente de teste espera sem limite: este alarme faz um teste travado falhar em vez de pendurar
@pytest.fixture(autouse=True)
def time_limit():
    def give_up(number, frame):
        raise TimeoutError("o teste passou de 10 s")

    previous = signal.signal(signal.SIGALRM, give_up)
    signal.alarm(TIME_LIMIT_SECONDS)
    yield
    signal.alarm(0)
    signal.signal(signal.SIGALRM, previous)


def open_message(**changes):
    return {
        "type": "open",
        "project": "api",
        "session": "api-dev",
        **changes,
    }


def connect(client):
    return client.websocket_connect(
        "/terminals/ws", headers={**LOCAL_HEADERS, **cookie_header(client)}
    )


def send_open(websocket, **changes):
    websocket.send_text(json.dumps(open_message(**changes)))


class Frames:
    def __init__(self, websocket):
        self.websocket = websocket
        self.texts = []
        self.data = b""
        self.closed_with = None

    def next(self):
        message = self.websocket.receive()
        if message["type"] == "websocket.close":
            self.closed_with = message.get("code", 1000)
        elif message.get("text") is not None:
            self.texts.append(json.loads(message["text"]))
        else:
            self.data += message["bytes"]
        return message

    def until(self, done):
        while self.closed_with is None and not done(self):
            self.next()
        return self


def read_ready_and_the_screen(websocket, finish=b"tamanho "):
    frames = Frames(websocket)
    return frames.until(lambda f: finish in f.data and f.data.endswith(b"\r\n"))


def closing_code(client, first_message):
    with connect(client) as websocket:
        if isinstance(first_message, bytes):
            websocket.send_bytes(first_message)
        else:
            websocket.send_text(first_message)
        frames = Frames(websocket).until(lambda f: False)
    return frames


def test_open_message_starts_the_stream(terminal_client):
    with connect(terminal_client) as websocket:
        send_open(websocket)
        frames = read_ready_and_the_screen(websocket)

    assert frames.texts[0] == {"type": "ready", "columns": 200, "rows": 51}
    assert b"tamanho 200x51" in frames.data
    positions = [frames.data.index(part) for part in (TEXT_BEFORE_COLOR, COLOR, CURSOR)]
    assert positions == sorted(positions)


@pytest.mark.parametrize(("status", "rows"), [("on", 51), ("off", 50), ("2", 52), ("5", 55)])
def test_the_status_bar_lines_count_in_the_height(
    terminal_client, fake_tmux_scenario, status, rows
):
    fake_tmux_scenario.update_session("api-dev", status=status)

    with connect(terminal_client) as websocket:
        send_open(websocket)
        frames = read_ready_and_the_screen(websocket)

    assert frames.texts[0]["rows"] == rows
    assert f"tamanho 200x{rows}".encode() in frames.data


def test_the_tmux_client_gets_the_exact_arguments_and_no_tmux_variable(
    terminal_client, fake_tmux_scenario, monkeypatch
):
    monkeypatch.setenv("TMUX", "/fora/de/um/tmux")

    with connect(terminal_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)
        (client,) = fake_tmux_scenario.attached()

    assert client["argv"] == [*ATTACH_ARGUMENTS, "=api-dev"]
    assert client["has_tmux_env"] is False
    assert client["size"] == (200, 51)


def test_a_session_name_with_space_and_accent_is_one_argument(
    terminal_client, fake_tmux_scenario, api_dir
):
    fake_tmux_scenario.add_session("ação 1", api_dir)

    with connect(terminal_client) as websocket:
        send_open(websocket, session="ação 1")
        read_ready_and_the_screen(websocket)
        (client,) = fake_tmux_scenario.attached()

    assert client["argv"] == [*ATTACH_ARGUMENTS, "=ação 1"]


# `cookie` é o do acesso do cliente ("do acesso"), nenhum, ou um valor que o servidor não conhece
@pytest.mark.parametrize(
    ("changes", "cookie", "code"),
    [
        ({}, None, 4401),
        ({}, "inventado", 4401),
        ({"token": TERMINAL_TOKEN}, "do acesso", 4400),
        ({"project": "nao-existe"}, "do acesso", 4404),
        ({"session": "site-dev"}, "do acesso", 4404),
        ({"session": "nao-existe"}, "do acesso", 4404),
        ({"session": "api"}, "do acesso", 4404),
        ({"project": "site"}, "do acesso", 4404),
    ],
)
def test_a_refused_open_closes_with_the_right_code_and_shows_nothing(
    terminal_client, fake_tmux_scenario, changes, cookie, code
):
    headers = dict(LOCAL_HEADERS)
    if cookie == "do acesso":
        headers.update(cookie_header(terminal_client))
    elif cookie is not None:
        headers["cookie"] = f"{ACCESS_COOKIE}={cookie}"

    with terminal_client.websocket_connect("/terminals/ws", headers=headers) as websocket:
        send_open(websocket, **changes)
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == code
    assert frames.texts == []
    assert frames.data == b""
    assert fake_tmux_scenario.attached() == []


@pytest.mark.parametrize("state", ["missing", "old", "no_server"])
def test_a_tmux_that_cannot_serve_closes_with_not_found(
    make_terminal_client, terminal_access, fake_tmux, fake_tmux_scenario, tmp_path, state
):
    tmux = Tmux(str(fake_tmux))
    if state == "missing":
        tmux = Tmux(str(tmp_path / "nao-existe"))
    elif state == "old":
        fake_tmux_scenario.update(version="tmux 3.1")
    else:
        fake_tmux_scenario.update(server=False)
    client = make_terminal_client(terminal_access, tmux)

    with connect(client) as websocket:
        send_open(websocket)
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == 4404
    assert fake_tmux_scenario.attached() == []


@pytest.mark.parametrize(
    "first_message",
    [
        "isto não é json",
        "[1, 2]",
        "null",
        json.dumps({"type": "open", "token": TERMINAL_TOKEN, "project": "api"}),
        json.dumps({**open_message(), "extra": "campo"}),
        json.dumps(open_message(token=123)),
        json.dumps(open_message(project=None)),
        json.dumps(open_message(session=["api-dev"])),
        json.dumps(open_message(type="close")),
        json.dumps(open_message(type=1)),
        json.dumps({}),
        b"\x00\x01binario",
    ],
)
def test_a_first_message_that_is_not_the_open_message_closes_with_400(
    terminal_client, fake_tmux_scenario, first_message
):
    frames = closing_code(terminal_client, first_message)

    assert frames.closed_with == 4400
    assert frames.data == b""
    assert fake_tmux_scenario.attached() == []


def test_no_first_message_in_time_closes_with_400(config, tracker, terminal_access, fake_tmux):
    app = FastAPI()
    add_terminal_routes(
        app, config, terminal_access, Tmux(str(fake_tmux)), first_message_seconds=0.3
    )
    client = TestClient(app, base_url="http://127.0.0.1")
    sign_in(client)

    with connect(client) as websocket:
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == 4400


# o token certo no endereço, no cabeçalho ou na mensagem nunca dá acesso: só o cookie de quem entrou
@pytest.mark.parametrize(
    ("url", "extra_headers", "changes", "code"),
    [
        (f"/terminals/ws?token={TERMINAL_TOKEN}", {}, {}, 4401),
        ("/terminals/ws", {"authorization": f"Bearer {TERMINAL_TOKEN}"}, {}, 4401),
        ("/terminals/ws", {"cookie": f"token={TERMINAL_TOKEN}"}, {}, 4401),
        ("/terminals/ws", {"cookie": f"{ACCESS_COOKIE}={TERMINAL_TOKEN}"}, {}, 4401),
        ("/terminals/ws", {}, {"token": TERMINAL_TOKEN}, 4400),
    ],
)
def test_the_access_only_comes_from_the_cookie(
    signed_out_client, fake_tmux_scenario, url, extra_headers, changes, code
):
    headers = {**LOCAL_HEADERS, **extra_headers}

    with signed_out_client.websocket_connect(url, headers=headers) as websocket:
        send_open(websocket, **changes)
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == code
    assert frames.texts == []
    assert fake_tmux_scenario.attached() == []


VERBS_THE_SERVER_MAY_USE = {"-V", "-u", "list-sessions", "show-options", "attach-session"}
WHAT_A_BROWSER_COULD_SEND = {
    "text": lambda websocket: websocket.send_text("ls\n"),
    "empty text": lambda websocket: websocket.send_text(""),
    "ctrl-c": lambda websocket: websocket.send_bytes(b"\x03"),
    "arrow": lambda websocket: websocket.send_bytes(b"\x1b[A"),
    "another open": lambda websocket: send_open(websocket),
}


@pytest.mark.parametrize("kind", list(WHAT_A_BROWSER_COULD_SEND))
def test_anything_the_browser_sends_after_the_first_message_closes_with_1008_and_reaches_nothing(
    terminal_client, fake_tmux_scenario, kind
):
    with connect(terminal_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)
        WHAT_A_BROWSER_COULD_SEND[kind](websocket)
        frames = Frames(websocket).until(lambda f: False)
        # o cliente do tmux ainda leria o stdin por mais um tempo se algo tivesse chegado
        time.sleep(0.3)
        (client,) = fake_tmux_scenario.attached()

    assert frames.closed_with == 1008
    assert {"type": "ended"} not in frames.texts
    assert client["stdin"] == b""


def test_the_session_is_untouched(terminal_client, fake_tmux_scenario):
    before = json.loads(fake_tmux_scenario.path.read_text())

    with connect(terminal_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)
        websocket.send_text("rm -rf /\n")
        Frames(websocket).until(lambda f: False)

    assert json.loads(fake_tmux_scenario.path.read_text()) == before
    verbs = {a for call in fake_tmux_scenario.calls() for a in call["argv"][:2]}
    assert verbs <= VERBS_THE_SERVER_MAY_USE | {"-T"}
    attaches = [c for c in fake_tmux_scenario.calls() if "attach-session" in c["argv"]]
    assert len(attaches) == 1
    assert "-r" in attaches[0]["argv"]


def test_no_function_writes_to_the_pty():
    viewer = (Path(__file__).parent.parent / "src" / "agentboard" / "viewer.py").read_text()

    for forbidden in ["os.write", ".write(", "send", "writer", "transport.write", "stdin.write"]:
        assert forbidden not in viewer, forbidden


def process_is_gone(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    # o laço do TestClient fecha antes de recolher o filho morto: um zumbi já não está vivo
    state = subprocess.run(
        ["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True
    ).stdout.strip()
    return state.startswith("Z")


def test_a_dead_child_nobody_collected_counts_as_gone_and_a_live_one_does_not():
    dead = subprocess.Popen(["true"])
    time.sleep(0.5)
    alive = subprocess.Popen(["sleep", "30"])
    try:
        assert process_is_gone(dead.pid)
        assert not process_is_gone(alive.pid)
    finally:
        alive.kill()
        alive.wait()
        dead.wait()
    assert process_is_gone(dead.pid)


def wait_until_gone(pid, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if process_is_gone(pid):
            return True
        time.sleep(0.05)
    return process_is_gone(pid)


@pytest.fixture
def the_clients_of_the_test(fake_tmux_scenario):
    yield
    # só encerra o que o servidor abriu neste teste, pelo PID que o falso anotou
    for client in fake_tmux_scenario.attached():
        try:
            os.kill(client["pid"], signal.SIGKILL)
        except ProcessLookupError:
            pass


def test_closing_the_socket_ends_the_client_and_leaves_the_session(
    terminal_client, fake_tmux_scenario, the_clients_of_the_test
):
    with connect(terminal_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)
        (client,) = fake_tmux_scenario.attached()
        started = time.monotonic()

    assert wait_until_gone(client["pid"], 2)
    assert time.monotonic() - started < 2
    assert "api-dev" in [
        s["name"] for s in json.loads(fake_tmux_scenario.path.read_text())["sessions"]
    ]


def test_closing_one_terminal_does_not_stop_the_other(
    terminal_client, fake_tmux_scenario, the_clients_of_the_test
):
    with connect(terminal_client) as first:
        send_open(first)
        read_ready_and_the_screen(first)
        with connect(terminal_client) as second:
            send_open(second, session="api-testes")
            read_ready_and_the_screen(second)
            by_name = {c["argv"][-1]: c for c in fake_tmux_scenario.attached()}
        assert wait_until_gone(by_name["=api-testes"]["pid"], 2)
        assert process_is_gone(by_name["=api-dev"]["pid"]) is False
        first.send_text("x")  # fecha o primeiro com 1008 só para encerrar o teste


def test_the_server_never_asks_tmux_to_kill_or_detach_anything(
    terminal_client, fake_tmux_scenario, the_clients_of_the_test
):
    with connect(terminal_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)

    time.sleep(0.2)
    words = {word for call in fake_tmux_scenario.calls() for word in call["argv"]}
    assert not words & {"kill-session", "kill-server", "detach-client", "kill-window", "kill-pane"}


CHECK_SECONDS = 0.2


@pytest.fixture
def watching_client(config, terminal_access, fake_tmux):
    app = FastAPI()
    add_terminal_routes(
        app, config, terminal_access, Tmux(str(fake_tmux)), check_seconds=CHECK_SECONDS
    )
    client = TestClient(app, base_url="http://127.0.0.1")
    sign_in(client)
    return client


def resize_of(frames):
    return next((t for t in frames.texts if t["type"] == "resize"), None)


def test_a_session_that_goes_away_sends_ended_and_closes_with_1000_in_two_seconds(
    watching_client, fake_tmux_scenario, the_clients_of_the_test
):
    with connect(watching_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)
        (client,) = fake_tmux_scenario.attached()
        started = time.monotonic()

        fake_tmux_scenario.remove_session("api-dev")
        frames = Frames(websocket).until(lambda f: False)

    assert {"type": "ended"} in frames.texts
    assert frames.closed_with == 1000
    assert time.monotonic() - started < 2
    assert wait_until_gone(client["pid"], 2)


def test_a_new_size_sends_resize_and_restarts_the_client_at_the_new_size(
    watching_client, fake_tmux_scenario, the_clients_of_the_test
):
    with connect(watching_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)
        (old,) = fake_tmux_scenario.attached()

        fake_tmux_scenario.update_session("api-dev", columns=100, rows=30)
        frames = Frames(websocket).until(lambda f: b"tamanho 100x31" in f.data)
        # fecha pelo lado do navegador para o laço do teste acabar
        websocket.send_text("x")

    assert resize_of(frames) == {"type": "resize", "columns": 100, "rows": 31}
    clients = fake_tmux_scenario.attached()
    assert len(clients) == 2
    assert clients[1]["size"] == (100, 31)
    assert wait_until_gone(old["pid"], 2)
    assert b"tamanho 100x31" in frames.data


def test_the_resize_comes_before_the_output_of_the_new_size(
    watching_client, fake_tmux_scenario, the_clients_of_the_test
):
    with connect(watching_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)
        fake_tmux_scenario.update_session("api-dev", columns=100, rows=30)
        order = []
        while b"tamanho 100x31" not in b"".join(part for kind, part in order if kind == "bytes"):
            message = websocket.receive()
            if message.get("text") is not None:
                order.append(("text", message["text"]))
            elif message.get("bytes") is not None:
                order.append(("bytes", message["bytes"]))
        websocket.send_text("x")

    kinds = [kind for kind, _ in order]
    resize_position = kinds.index("text")
    seen = b""
    new_screen = None
    for position, (kind, part) in enumerate(order):
        if kind == "bytes":
            seen += part
            if b"tamanho 100x31" in seen:
                new_screen = position
                break
    assert new_screen is not None
    assert resize_position < new_screen
    assert kinds.count("text") == 1


def test_changing_only_the_status_line_restarts_with_fewer_rows(
    watching_client, fake_tmux_scenario, the_clients_of_the_test
):
    with connect(watching_client) as websocket:
        send_open(websocket)
        frames = read_ready_and_the_screen(websocket)
        assert frames.texts[0]["rows"] == 51

        fake_tmux_scenario.update_session("api-dev", status="off")
        frames = Frames(websocket).until(lambda f: b"tamanho 200x50" in f.data)
        websocket.send_text("x")

    assert resize_of(frames) == {"type": "resize", "columns": 200, "rows": 50}
    assert fake_tmux_scenario.attached()[1]["size"] == (200, 50)


def test_without_a_change_the_client_is_never_restarted(
    watching_client, fake_tmux_scenario, the_clients_of_the_test
):
    with connect(watching_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)
        time.sleep(CHECK_SECONDS * 6)
        websocket.send_text("x")
        frames = Frames(websocket).until(lambda f: False)

    assert len(fake_tmux_scenario.attached()) == 1
    assert [t for t in frames.texts if t["type"] == "resize"] == []


def read_until_closed_or_quiet(websocket, quiet_seconds):
    time.sleep(quiet_seconds)
    websocket.send_text("x")
    return Frames(websocket).until(lambda f: False)


def test_one_failed_check_is_not_taken_as_the_session_ending(
    watching_client, fake_tmux_scenario, the_clients_of_the_test
):
    with connect(watching_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)
        # uma consulta que falha parece uma lista vazia, e a sessão segue viva
        fake_tmux_scenario.update(list_failures_left=1)
        frames = read_until_closed_or_quiet(websocket, 3)

    assert {"type": "ended"} not in frames.texts
    assert frames.closed_with == 1008
    assert len(fake_tmux_scenario.attached()) == 1


def test_two_failed_checks_in_a_row_count_as_the_session_being_gone(
    watching_client, fake_tmux_scenario, the_clients_of_the_test
):
    with connect(watching_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)
        fake_tmux_scenario.update(list_failures_left=2)
        frames = Frames(websocket).until(lambda f: False)

    assert {"type": "ended"} in frames.texts
    assert frames.closed_with == 1000


def test_only_one_check_runs_at_a_time_for_a_terminal(
    watching_client, fake_tmux_scenario, the_clients_of_the_test
):
    fake_tmux_scenario.update(list_delay=0.5)
    with connect(watching_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)
        before = len([c for c in fake_tmux_scenario.calls() if "list-sessions" in c["argv"]])
        time.sleep(1.2)
        after = len([c for c in fake_tmux_scenario.calls() if "list-sessions" in c["argv"]])
        websocket.send_text("x")

    # com 0,5 s por consulta e 0,2 s de intervalo, uma de cada vez dá no máximo 2 em 1,2 s
    assert after - before <= 2


def test_the_exit_screen_of_the_tmux_client_never_reaches_the_browser(
    watching_client, fake_tmux_scenario, the_clients_of_the_test
):
    with connect(watching_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)

        fake_tmux_scenario.remove_session("api-dev")
        frames = Frames(websocket).until(lambda f: False)

    # o tmux limpa a tela e escreve "[exited]" ao sair: isso apagaria o último conteúdo
    assert b"[exited]" not in frames.data
    assert b"\x1b[?1049l" not in frames.data
    assert b"\x1b[2J" not in frames.data
    assert {"type": "ended"} in frames.texts
    assert frames.closed_with == 1000


def test_nothing_after_the_exit_screen_is_forwarded_either(
    terminal_client, fake_tmux_scenario, the_clients_of_the_test
):
    fake_tmux_scenario.update(
        exit_output=["\x1b[?1049l", "[exited]\r\n", "mais um trecho\r\n"],
    )
    with connect(terminal_client) as websocket:
        send_open(websocket)
        read_ready_and_the_screen(websocket)
        fake_tmux_scenario.remove_session("api-dev")
        frames = Frames(websocket).until(lambda f: False)

    assert b"[exited]" not in frames.data
    assert b"mais um trecho" not in frames.data
    assert frames.closed_with == 1000


# o anyio (o TestClient, por exemplo) pode cancelar a conexão enquanto ela espera as tarefas que
# acabou de cancelar. a espera vai até o fim, e o cancelamento que sobe é o do anyio, que o escopo
# reconhece
def test_stopping_tasks_under_a_cancel_scope_waits_for_them_and_the_scope_catches_its_cancel():
    finished = []

    async def slow_to_stop():
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            await asyncio.shield(asyncio.sleep(0.2))
            finished.append(True)
            raise

    async def stop_while_cancelled():
        with anyio.CancelScope() as scope:
            task = asyncio.create_task(slow_to_stop())
            await asyncio.sleep(0)
            asyncio.get_running_loop().call_later(0.05, scope.cancel)
            await stop_tasks(task)
        return scope.cancelled_caught, task.cancelled()

    assert anyio.run(stop_while_cancelled) == (True, True)
    assert finished == [True]
