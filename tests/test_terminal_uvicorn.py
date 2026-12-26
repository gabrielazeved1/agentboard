import socket
import threading
import time

import pytest
import uvicorn
from websockets.exceptions import ConnectionClosed, InvalidStatus
from websockets.sync.client import connect

from cidadolandia.__main__ import build_server_config
from cidadolandia.api import create_app
from cidadolandia.config import Config
from cidadolandia.terminals import TerminalAccess
from cidadolandia.tmux import Tmux

TOKEN = "token-do-teste-uvicorn-" + "y" * 20
OPEN = '{"type":"open","token":"%s","project":"api","session":"api-dev"}' % TOKEN
STARTUP_SECONDS = 10


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


# o Uvicorn de verdade, com a biblioteca websockets: é este teste que garante a dependência nova
@pytest.fixture
def running_server(config, tracker, fake_tmux):
    port = free_port()
    own_config = Config(projects=config.projects, port=port, silence_seconds=300)
    access = TerminalAccess(
        enabled=True,
        token=TOKEN,
        allowed_origins=frozenset({f"http://127.0.0.1:{port}", f"http://localhost:{port}"}),
    )
    app = create_app(
        own_config, tracker, write=lambda text: None, access=access, tmux=Tmux(str(fake_tmux))
    )
    server = uvicorn.Server(build_server_config(own_config, app))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + STARTUP_SECONDS
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.02)
    assert server.started, "o servidor não subiu"
    yield port
    server.should_exit = True
    thread.join(timeout=STARTUP_SECONDS)


def url_of(port):
    return f"ws://127.0.0.1:{port}/terminals/ws"


def test_the_right_origin_and_a_good_first_message_get_ready(running_server):
    port = running_server

    with connect(url_of(port), origin=f"http://127.0.0.1:{port}", open_timeout=5) as websocket:
        websocket.send(OPEN)
        first = websocket.recv(timeout=5)

    assert '"type":"ready"' in first.replace(" ", "")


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

    with connect(url_of(port), origin=f"http://127.0.0.1:{port}", open_timeout=5) as websocket:
        websocket.send("x" * 3000)
        with pytest.raises(ConnectionClosed) as closed:
            websocket.recv(timeout=5)

    assert closed.value.rcvd.code == 1009
