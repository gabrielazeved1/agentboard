import json
import os
import signal
import socket
import threading
import time
import urllib.request

import pytest
import uvicorn
from conftest import load_event
from websockets.exceptions import ConnectionClosed, InvalidStatus
from websockets.sync.client import connect

from agentboard.__main__ import build_server_config
from agentboard.api import create_app
from agentboard.config import Config
from agentboard.terminals import TerminalAccess
from agentboard.tmux import Tmux

TOKEN = "token-do-teste-uvicorn-" + "y" * 20
OPEN = '{"type":"open","project":"api","session":"api-dev"}'
STARTUP_SECONDS = 10


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def serve(config, tracker, fake_tmux, control=False):
    port = free_port()
    own_config = Config(projects=config.projects, port=port, silence_seconds=300)
    access = TerminalAccess(
        enabled=True,
        token=TOKEN,
        allowed_origins=frozenset({f"http://127.0.0.1:{port}", f"http://localhost:{port}"}),
        control=control,
    )
    app = create_app(
        own_config, tracker, write=lambda text: None, access=access, tmux=Tmux(str(fake_tmux))
    )
    server = uvicorn.Server(build_server_config(own_config, app, control=control))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + STARTUP_SECONDS
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.02)
    assert server.started, "o servidor não subiu"
    yield port
    server.should_exit = True
    thread.join(timeout=STARTUP_SECONDS)


# o Uvicorn de verdade, com a biblioteca websockets: é este teste que garante a dependência nova
@pytest.fixture
def running_server(config, tracker, fake_tmux):
    yield from serve(config, tracker, fake_tmux)


# o mesmo, com o controle ligado: o limite de uma mensagem sobe para 128 KiB
@pytest.fixture
def running_control_server(config, tracker, fake_tmux):
    yield from serve(config, tracker, fake_tmux, control=True)


def url_of(port):
    return f"ws://127.0.0.1:{port}/terminals/ws"


# entra como a página, por HTTP com a origem local, e devolve o cookie do acesso
def access_cookie_of(port):
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/terminals/login",
        data=json.dumps({"token": TOKEN}).encode(),
        headers={"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{port}"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        return response.headers["Set-Cookie"].split(";")[0]


# o navegador manda o cookie do acesso no aperto de mão, como aqui
def open_socket(port, cookie=None):
    return connect(
        url_of(port),
        origin=f"http://127.0.0.1:{port}",
        open_timeout=5,
        additional_headers={"Cookie": cookie or access_cookie_of(port)},
    )


def test_the_right_origin_and_a_good_first_message_get_ready(running_server):
    port = running_server

    with open_socket(port) as websocket:
        websocket.send(OPEN)
        first = websocket.recv(timeout=5)

    assert '"type":"ready"' in first.replace(" ", "")


def test_the_login_answers_with_the_access_cookie_and_its_flags(running_server):
    port = running_server
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/terminals/login",
        data=json.dumps({"token": TOKEN}).encode(),
        headers={"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{port}"},
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=5) as response:
        set_cookie = response.headers["Set-Cookie"]

    assert set_cookie.startswith("agentboard_access=")
    assert TOKEN not in set_cookie
    for flag in ("HttpOnly", "Max-Age=28800", "Path=/terminals", "SameSite=strict"):
        assert flag in set_cookie, flag


def closing_code(port, cookie_headers, message):
    with connect(
        url_of(port),
        origin=f"http://127.0.0.1:{port}",
        open_timeout=5,
        additional_headers=cookie_headers,
    ) as websocket:
        websocket.send(message)
        with pytest.raises(ConnectionClosed) as closed:
            websocket.recv(timeout=5)
    return closed.value.rcvd.code


def test_without_the_access_cookie_the_connection_closes_with_4401(running_server):
    assert closing_code(running_server, {}, OPEN) == 4401


def test_the_old_message_with_the_token_closes_with_4400_even_with_the_cookie(running_server):
    port = running_server
    old = json.dumps({"type": "open", "project": "api", "session": "api-dev", "token": TOKEN})

    assert closing_code(port, {"Cookie": access_cookie_of(port)}, old) == 4400


def test_a_wrong_origin_fails_the_handshake_with_403(running_server):
    with pytest.raises(InvalidStatus) as refused:
        connect(url_of(running_server), origin="https://exemplo.com", open_timeout=5)

    assert refused.value.response.status_code == 403


def test_no_origin_fails_the_handshake_with_403(running_server):
    with pytest.raises(InvalidStatus) as refused:
        connect(url_of(running_server), open_timeout=5)

    assert refused.value.response.status_code == 403


def test_a_first_message_over_2048_bytes_closes_with_1009(running_server):
    port = running_server

    with open_socket(port) as websocket:
        websocket.send("x" * 3000)
        with pytest.raises(ConnectionClosed) as closed:
            websocket.recv(timeout=5)

    assert closed.value.rcvd.code == 1009


def process_is_gone(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    return False


def wait_until_gone(pid, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if process_is_gone(pid):
            return True
        time.sleep(0.05)
    return process_is_gone(pid)


def test_a_client_that_ignores_sigterm_is_killed_within_three_seconds(
    running_server, fake_tmux_scenario
):
    port = running_server
    fake_tmux_scenario.update(ignore_sigterm=True)
    with open_socket(port) as websocket:
        websocket.send(OPEN)
        received = b""
        while b"tamanho " not in received:
            frame = websocket.recv(timeout=5)
            if isinstance(frame, bytes):
                received += frame
        (client,) = fake_tmux_scenario.attached()
        started = time.monotonic()
    try:
        assert wait_until_gone(client["pid"], 3)
        assert time.monotonic() - started < 3.5
        # o cliente teimoso ignorou o pedido educado, então só o kill o encerrou
        assert fake_tmux_scenario.attached()[0]["terminated"] is False
    finally:
        if not process_is_gone(client["pid"]):
            os.kill(client["pid"], signal.SIGKILL)


def test_a_connection_dropped_without_a_clean_close_also_ends_the_client(
    running_server, fake_tmux_scenario
):
    port = running_server
    with open_socket(port) as websocket:
        websocket.send(OPEN)
        received = b""
        while b"tamanho " not in received:
            frame = websocket.recv(timeout=5)
            if isinstance(frame, bytes):
                received += frame
        (client,) = fake_tmux_scenario.attached()

        # derruba o TCP sem a mensagem de fechamento do websocket, como um navegador que some
        websocket.socket.shutdown(socket.SHUT_RDWR)
        websocket.socket.close()

    try:
        assert wait_until_gone(client["pid"], 3)
    finally:
        if not process_is_gone(client["pid"]):
            os.kill(client["pid"], signal.SIGKILL)


def post_event(port, **overrides):
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/events",
        data=json.dumps(load_event("user_prompt_submit", **overrides)).encode(),
        headers={"content-type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        return response.status


def read_states(port):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/state", timeout=5) as response:
        return {item["name"]: item["state"] for item in json.load(response)["projects"]}


def open_terminals(port, how_many):
    sessions = [("api", "api-dev"), ("api", "api-testes"), ("site", "site-dev")]
    opened = []
    for number in range(how_many):
        project, session = sessions[number % len(sessions)]
        websocket = open_socket(port).__enter__()
        websocket.send(json.dumps({"type": "open", "project": project, "session": session}))
        websocket.recv(timeout=5)
        opened.append(websocket)
    return opened


@pytest.mark.parametrize("tmux_problem", ["lento", "falhando"])
def test_the_state_of_the_folders_keeps_updating_with_five_terminals_open(
    running_server, fake_tmux_scenario, api_dir, tmux_problem
):
    port = running_server
    terminals = open_terminals(port, 5)
    if tmux_problem == "lento":
        fake_tmux_scenario.update(list_delay=1.0)
    else:
        fake_tmux_scenario.update(list_failure={"stderr": "falha qualquer", "code": 9})
    try:
        # a primeira conferência de cada terminal só roda depois do intervalo de 2 s: o evento
        # chega com as cinco conferências já em andamento
        time.sleep(2.4)
        started = time.monotonic()
        assert post_event(port, cwd=str(api_dir)) == 204
        states = read_states(port)
        elapsed = time.monotonic() - started
    finally:
        for websocket in terminals:
            websocket.close()

    assert states["api"] == "working"
    assert elapsed < 2


# --- feature 006: o controle com o Uvicorn de verdade (o TestClient ignora o ws_max_size) ---

OPEN_CONTROL = json.dumps(
    {"type": "open", "project": "api", "session": "api-dev", "mode": "control"}
)


def open_for_typing(port):
    websocket = open_socket(port).__enter__()
    websocket.send(OPEN_CONTROL)
    texts, received = [], b""
    while len(texts) < 2 or b"tamanho " not in received:
        frame = websocket.recv(timeout=5)
        if isinstance(frame, bytes):
            received += frame
        else:
            texts.append(json.loads(frame))
    assert texts[1] == {"type": "control", "enabled": True}
    return websocket


# como o JSON.stringify do navegador: em UTF-8, sem escapar o que não é ASCII
def input_of(text):
    return json.dumps({"type": "input", "data": text}, ensure_ascii=False)


def wait_until(condition, seconds=5):
    deadline = time.monotonic() + seconds
    while not condition() and time.monotonic() < deadline:
        time.sleep(0.05)
    return condition()


def test_an_input_of_20100_characters_reaches_the_session_whole(
    running_control_server, fake_tmux_scenario
):
    text = "🙂" * 20_100

    with open_for_typing(running_control_server) as websocket:
        websocket.send(input_of(text))
        assert wait_until(lambda: "".join(fake_tmux_scenario.typed()) == text)

    assert len(fake_tmux_scenario.typed()) >= 2


def test_a_message_over_128_kib_closes_with_1009_and_delivers_nothing(
    running_control_server, fake_tmux_scenario
):
    with open_for_typing(running_control_server) as websocket:
        websocket.send(input_of("a" * 140_000))
        with pytest.raises(ConnectionClosed) as closed:
            while True:
                websocket.recv(timeout=5)

    assert closed.value.rcvd.code == 1009
    time.sleep(0.3)
    assert fake_tmux_scenario.typed() == []


def test_without_the_control_a_message_over_2048_bytes_still_closes_with_1009(
    running_server, fake_tmux_scenario
):
    port = running_server

    with open_socket(port) as websocket:
        websocket.send(OPEN_CONTROL)
        websocket.recv(timeout=5)
        websocket.send(input_of("a" * 3000))
        with pytest.raises(ConnectionClosed) as closed:
            while True:
                websocket.recv(timeout=5)

    assert closed.value.rcvd.code == 1009
    assert fake_tmux_scenario.typed() == []


def test_a_failed_delivery_is_told_and_the_screen_keeps_streaming(
    running_control_server, fake_tmux_scenario
):
    fake_tmux_scenario.update(send_failure={"stderr": "falhou", "code": 1})

    with open_for_typing(running_control_server) as websocket:
        websocket.send(input_of("perdido"))
        texts, received = [], b""
        while {"type": "input_failed"} not in texts:
            frame = websocket.recv(timeout=5)
            if isinstance(frame, str):
                texts.append(json.loads(frame))
        # a tela continua: uma mudança de tamanho reabre o cliente e a tela nova chega
        fake_tmux_scenario.update_session("api-dev", columns=150)
        while b"tamanho 150x" not in received:
            frame = websocket.recv(timeout=6)
            if isinstance(frame, bytes):
                received += frame
            else:
                texts.append(json.loads(frame))

    assert {"type": "resize", "columns": 150, "rows": 51} in texts
    assert fake_tmux_scenario.typed() == []


def test_keys_waiting_when_the_connection_closes_are_not_delivered_later(
    running_control_server, fake_tmux_scenario
):
    fake_tmux_scenario.update(send_delay=1)

    with open_for_typing(running_control_server) as websocket:
        for text in ["um", "dois", "tres"]:
            websocket.send(input_of(text))
    time.sleep(2)

    assert fake_tmux_scenario.typed() == []
