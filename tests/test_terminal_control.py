import json
import os
import signal
import time

import pytest
from conftest import ACCESS_COOKIE, LOCAL_ORIGINS, cookie_header, post_event, sign_in
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.testclient import WebSocketDenialResponse
from starlette.websockets import WebSocketDisconnect
from terminal_ws import (  # noqa: F401  (time_limit é uma fixture automática)
    LOCAL_HEADERS,
    ORIGIN,
    Frames,
    connect,
    read_ready_and_the_screen,
    send_open,
    time_limit,
)

from agentboard.terminal_api import add_terminal_routes
from agentboard.terminals import TerminalAccess
from agentboard.tmux import Tmux

CONTROL_ON = {"type": "control", "enabled": True}
CONTROL_OFF = {"type": "control", "enabled": False}
REFUSED_HANDSHAKE = (WebSocketDisconnect, WebSocketDenialResponse)


def send_input(websocket, data):
    websocket.send_text(json.dumps({"type": "input", "data": data}))


def control_frames(frames):
    return [text for text in frames.texts if text.get("type") == "control"]


# --- história 2: só funciona com o controle ligado e o mesmo token ---


@pytest.mark.parametrize("mode", ["control", "view"])
def test_a_connection_with_a_mode_hears_control_once_right_after_ready(
    control_client, fake_tmux_scenario, mode
):
    with connect(control_client) as websocket:
        send_open(websocket, mode=mode)
        frames = read_ready_and_the_screen(websocket)

    assert frames.texts[0]["type"] == "ready"
    assert frames.texts[1] == CONTROL_ON
    assert control_frames(frames) == [CONTROL_ON]
    assert fake_tmux_scenario.typed() == []


def test_a_server_without_the_control_says_so_to_a_connection_with_a_mode(
    terminal_client, fake_tmux_scenario
):
    with connect(terminal_client) as websocket:
        send_open(websocket, mode="control")
        frames = read_ready_and_the_screen(websocket)

    assert frames.texts[0]["type"] == "ready"
    assert control_frames(frames) == [CONTROL_OFF]
    assert fake_tmux_scenario.typed() == []


@pytest.mark.parametrize("client_fixture", ["control_client", "terminal_client"])
def test_a_connection_without_a_mode_hears_no_control_frame_at_all(
    request, fake_tmux_scenario, client_fixture
):
    client = request.getfixturevalue(client_fixture)

    with connect(client) as websocket:
        send_open(websocket)
        frames = read_ready_and_the_screen(websocket)

    assert [text["type"] for text in frames.texts] == ["ready"]
    assert fake_tmux_scenario.typed() == []


@pytest.mark.parametrize("mode", ["x", "", "CONTROL", "View", 1, None, True, ["control"]])
def test_a_mode_that_is_not_view_or_control_closes_with_400(
    control_client, fake_tmux_scenario, mode
):
    with connect(control_client) as websocket:
        send_open(websocket, mode=mode)
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == 4400
    assert frames.texts == []
    assert frames.data == b""
    assert fake_tmux_scenario.attached() == []


def test_an_open_message_with_another_extra_field_still_closes_with_400(control_client):
    with connect(control_client) as websocket:
        send_open(websocket, mode="control", extra="campo")
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == 4400


# nesta fase nenhuma tecla é entregue: o `input` ainda é recusado em toda forma
@pytest.mark.parametrize(
    ("client_fixture", "open_changes"),
    [
        ("control_client", {"mode": "view"}),
        ("control_client", {}),
        ("terminal_client", {"mode": "control"}),
        ("terminal_client", {"mode": "view"}),
        ("terminal_client", {}),
    ],
)
def test_an_input_that_the_connection_may_not_send_closes_with_1008_and_reaches_nothing(
    request, fake_tmux_scenario, client_fixture, open_changes
):
    client = request.getfixturevalue(client_fixture)

    with connect(client) as websocket:
        send_open(websocket, **open_changes)
        read_ready_and_the_screen(websocket)
        send_input(websocket, "ls\r")
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == 1008
    assert fake_tmux_scenario.typed() == []


# `cookie` é o do acesso do cliente ("do acesso"), nenhum, ou um valor que o servidor não conhece
@pytest.mark.parametrize(
    ("changes", "cookie", "code"),
    [
        ({}, None, 4401),
        ({}, "inventado", 4401),
        ({"project": "nao-existe"}, "do acesso", 4404),
        ({"session": "nao-existe"}, "do acesso", 4404),
        ({"session": "site-dev"}, "do acesso", 4404),
        ({"project": "site"}, "do acesso", 4404),
    ],
)
def test_the_same_refusals_of_the_view_apply_to_the_control(
    control_client, fake_tmux_scenario, changes, cookie, code
):
    headers = dict(LOCAL_HEADERS)
    if cookie == "do acesso":
        headers.update(cookie_header(control_client))
    elif cookie is not None:
        headers["cookie"] = f"{ACCESS_COOKIE}={cookie}"

    with control_client.websocket_connect("/terminals/ws", headers=headers) as websocket:
        send_open(websocket, mode="control", **changes)
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == code
    assert frames.texts == []
    assert frames.data == b""
    assert fake_tmux_scenario.attached() == []
    assert fake_tmux_scenario.typed() == []


@pytest.mark.parametrize(
    "origin", [None, "https://exemplo.com", "http://127.0.0.1.evil.com", "null"]
)
def test_the_control_is_refused_at_the_handshake_without_a_good_origin(
    control_client, fake_tmux_scenario, origin
):
    headers = {"host": "127.0.0.1"} if origin is None else {"host": "127.0.0.1", "origin": origin}

    with pytest.raises(REFUSED_HANDSHAKE):
        with control_client.websocket_connect("/terminals/ws", headers=headers):
            pass

    assert fake_tmux_scenario.calls() == []


def test_the_control_is_refused_with_a_host_that_is_not_local(control_client, fake_tmux_scenario):
    with pytest.raises(REFUSED_HANDSHAKE):
        with control_client.websocket_connect(
            "/terminals/ws", headers={"origin": ORIGIN, "host": "evil.com"}
        ):
            pass

    assert fake_tmux_scenario.calls() == []


def test_the_pages_own_origin_and_host_go_on_to_the_open_message(control_client):
    # sem o cookie do acesso, a conversa chega até a conferência dele
    with control_client.websocket_connect("/terminals/ws", headers=LOCAL_HEADERS) as websocket:
        send_open(websocket, mode="control")
        closed = websocket.receive()

    assert closed == {"type": "websocket.close", "code": 4401, "reason": ""}


# --- história 1: o que se digita chega à sessão ---

ATTACH_ARGUMENTS = ["-u", "-T", "256,RGB", "attach-session", "-r", "-f", "ignore-size", "-t"]
CHECK_SECONDS = 0.2


@pytest.fixture(autouse=True)
def the_clients_of_the_test(fake_tmux_scenario):
    yield
    # só encerra o que o servidor abriu neste teste, pelo PID que o falso anotou
    for client in fake_tmux_scenario.attached():
        try:
            os.kill(client["pid"], signal.SIGKILL)
        except ProcessLookupError:
            pass


@pytest.fixture
def make_watching_control_client(config, control_access, fake_tmux):
    def make(check_seconds):
        app = FastAPI()
        add_terminal_routes(
            app, config, control_access, Tmux(str(fake_tmux)), check_seconds=check_seconds
        )
        client = TestClient(app, base_url="http://127.0.0.1")
        sign_in(client)
        return client

    return make


def wait_until(condition, seconds=2):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.02)
    return condition()


def typed_text(scenario, session=None):
    return "".join(scenario.typed(session))


def test_what_is_typed_reaches_the_session_and_the_server_answers_nothing(
    make_watching_control_client, fake_tmux_scenario
):
    client = make_watching_control_client(CHECK_SECONDS)

    with connect(client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        send_input(websocket, "echo oi\r")
        assert wait_until(lambda: fake_tmux_scenario.typed() == ["echo oi\r"])
        # sem eco nem confirmação: depois de acabar a sessão, o único quadro novo é o `ended`
        fake_tmux_scenario.remove_session("api-dev")
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == 1000
    assert frames.texts == [{"type": "ended"}]


def test_messages_arrive_in_the_order_they_were_sent(control_client, fake_tmux_scenario):
    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        for data in ["a", "b", "\x1b[A", "\r", "\x03"]:
            send_input(websocket, data)
        wait_until(lambda: typed_text(fake_tmux_scenario) == "ab\x1b[A\r\x03")

    assert typed_text(fake_tmux_scenario) == "ab\x1b[A\r\x03"


AWKWARD_TEXTS = [
    "-n",
    "Enter",
    "C-c",
    "kill-session",
    "-l -- Enter C-c kill-session",
    "$(touch /tmp/x)",
    "`id`",
    "a;b && c | d > e",
    "aspas \" e '",
    "ação ñ 🙂",
    "linha 1\rlinha 2\r",
]


@pytest.mark.parametrize("text", AWKWARD_TEXTS)
def test_awkward_text_arrives_equal(control_client, fake_tmux_scenario, text):
    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        send_input(websocket, text)
        wait_until(lambda: typed_text(fake_tmux_scenario) == text)

    assert typed_text(fake_tmux_scenario) == text


def test_two_connections_deliver_to_their_own_session_and_nothing_goes_elsewhere(
    control_client, fake_tmux_scenario
):
    with connect(control_client) as first, connect(control_client) as second:
        send_open(first, mode="control")
        read_ready_and_the_screen(first)
        send_open(second, mode="control", session="api-testes")
        read_ready_and_the_screen(second)
        send_input(first, "um")
        send_input(second, "dois")
        wait_until(lambda: len(fake_tmux_scenario.typed()) == 2)

    assert fake_tmux_scenario.typed("api-dev") == ["um"]
    assert fake_tmux_scenario.typed("api-testes") == ["dois"]
    assert fake_tmux_scenario.typed("site-dev") == []


def test_two_connections_to_the_same_session_both_deliver(control_client, fake_tmux_scenario):
    with connect(control_client) as first, connect(control_client) as second:
        for websocket in (first, second):
            send_open(websocket, mode="control")
            read_ready_and_the_screen(websocket)
        send_input(first, "a")
        send_input(second, "b")
        wait_until(lambda: sorted(fake_tmux_scenario.typed()) == ["a", "b"])

    assert sorted(fake_tmux_scenario.typed()) == ["a", "b"]


def raw(websocket, kind):
    if kind == "bytes":
        websocket.send_bytes(b'{"type":"input","data":"ls"}')
    else:
        websocket.send_text(kind)


@pytest.mark.parametrize(
    "bad",
    [
        '{"type":"input"}',
        '{"type":"input","data":""}',
        '{"type":"input","data":"a\\u0000b"}',
        '{"type":"input","data":"ls","extra":1}',
        '{"type":"output","data":"ls"}',
        '{"type":"input","data":1}',
        json.dumps({"type": "input", "data": "a" * 20_101}),
        "isto não é json",
        "[]",
        "bytes",
    ],
)
def test_an_invalid_message_closes_with_1008_and_delivers_nothing(
    control_client, fake_tmux_scenario, bad
):
    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        raw(websocket, bad)
        frames = Frames(websocket).until(lambda f: False)
        time.sleep(0.2)

    assert frames.closed_with == 1008
    assert fake_tmux_scenario.typed() == []


def test_a_valid_message_of_exactly_the_limit_is_accepted(control_client, fake_tmux_scenario):
    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        send_input(websocket, "a" * 20_100)
        wait_until(lambda: len(typed_text(fake_tmux_scenario)) == 20_100)

    assert typed_text(fake_tmux_scenario) == "a" * 20_100


def test_more_than_200000_pending_characters_closes_with_1008(control_client, fake_tmux_scenario):
    fake_tmux_scenario.update(send_delay=5)

    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        for _ in range(11):
            send_input(websocket, "a" * 20_000)
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == 1008
    assert fake_tmux_scenario.typed() == []


def test_the_viewing_client_stays_read_only_whatever_is_typed(control_client, fake_tmux_scenario):
    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        send_input(websocket, "ls\r")
        send_input(websocket, "\x03")
        wait_until(lambda: typed_text(fake_tmux_scenario) == "ls\r\x03")
        time.sleep(0.3)
        (client,) = fake_tmux_scenario.attached()

    assert client["stdin"] == b""
    assert client["argv"] == [*ATTACH_ARGUMENTS, "=api-dev"]
    assert "-r" in client["argv"]


VERBS_THE_SERVER_MAY_USE = {"-V", "-u", "list-sessions", "show-options", "attach-session", "-T"}
FORBIDDEN_VERBS = {
    "kill-session",
    "kill-server",
    "kill-window",
    "kill-pane",
    "resize-window",
    "resize-pane",
    "select-window",
    "select-pane",
    "detach-client",
    "new-session",
    "run-shell",
    "load-buffer",
    "paste-buffer",
    "pipe-pane",
}


def test_the_server_asks_tmux_for_nothing_but_the_known_verbs_and_changes_nothing(
    control_client, fake_tmux_scenario
):
    before = json.loads(fake_tmux_scenario.path.read_text())

    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        send_input(websocket, "kill-session -t api-dev\r")
        wait_until(lambda: fake_tmux_scenario.typed())

    verbs = {a for call in fake_tmux_scenario.calls() for a in call["argv"][:2]}
    assert verbs <= VERBS_THE_SERVER_MAY_USE | {"send-keys"}
    # o texto digitado é um argumento do send-keys, nunca um verbo que o servidor pede
    asked = [call["argv"] for call in fake_tmux_scenario.calls() if "send-keys" not in call["argv"]]
    assert not FORBIDDEN_VERBS & {word for argv in asked for word in argv}
    assert json.loads(fake_tmux_scenario.path.read_text()) == before


def test_the_state_of_the_folders_keeps_updating_while_typing(
    control_client, fake_tmux_scenario, api_dir
):
    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        send_input(websocket, "a" * 5000)

        response = post_event(control_client, "user_prompt_submit", cwd=str(api_dir))
        assert response.status_code == 204

        def api_is_working():
            projects = {p["name"]: p for p in control_client.get("/state").json()["projects"]}
            return projects["api"]["state"] != "idle"

        assert wait_until(api_is_working, seconds=2)


def test_when_the_session_leaves_the_project_the_next_keys_do_not_arrive_and_the_page_is_told(
    make_watching_control_client, fake_tmux_scenario, tmp_path
):
    # a conferência da conexão fica longe (4 s) para o servidor ainda não ter dado a sessão por
    # perdida quando a entrega, que confere a cada segundo, perceber primeiro
    client = make_watching_control_client(4)
    outside = tmp_path / "fora-do-projeto"
    outside.mkdir()

    with connect(client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        send_input(websocket, "a")
        assert wait_until(lambda: fake_tmux_scenario.typed() == ["a"])
        fake_tmux_scenario.update_session("api-dev", path=str(outside))
        time.sleep(1.2)
        send_input(websocket, "b")
        frames = Frames(websocket).until(lambda f: {"type": "input_failed"} in f.texts)

    assert {"type": "input_failed"} in frames.texts
    assert fake_tmux_scenario.typed() == ["a"]


# --- história 5: colar qualquer texto sem surpresa ---


@pytest.mark.parametrize("character", ["a", "🙂"])
def test_a_paste_of_20100_characters_arrives_whole_in_pieces_of_at_most_8000_bytes(
    control_client, fake_tmux_scenario, character
):
    text = character * 20_100

    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        send_input(websocket, text)
        wait_until(lambda: typed_text(fake_tmux_scenario) == text, seconds=5)

    pieces = fake_tmux_scenario.typed()
    assert "".join(pieces) == text
    assert len(pieces) >= 2
    assert all(len(piece.encode()) <= 8000 for piece in pieces)


PASTED = [
    "a\rb\rc\r",
    "echo '$(whoami)' \"a;b\" | cat; Enter C-c kill-session\r",
    "-n `id` && x || y > z < w \\ \\\\ $HOME",
]


@pytest.mark.parametrize("text", PASTED)
def test_pasted_text_arrives_equal_and_asks_tmux_for_nothing_else(
    control_client, fake_tmux_scenario, text
):
    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        send_input(websocket, text)
        wait_until(lambda: typed_text(fake_tmux_scenario) == text)

    assert typed_text(fake_tmux_scenario) == text
    verbs = {a for call in fake_tmux_scenario.calls() for a in call["argv"][:2]}
    assert verbs <= VERBS_THE_SERVER_MAY_USE | {"send-keys"}


# --- história 7: sem sessão e sem conexão, nada é digitado às cegas ---


def test_a_session_that_ends_sends_ended_closes_with_1000_and_later_keys_go_nowhere(
    make_watching_control_client, fake_tmux_scenario
):
    client = make_watching_control_client(CHECK_SECONDS)

    with connect(client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        started = time.monotonic()
        fake_tmux_scenario.remove_session("api-dev")
        frames = Frames(websocket).until(lambda f: False)
        elapsed = time.monotonic() - started

    assert frames.texts[-1] == {"type": "ended"}
    assert frames.closed_with == 1000
    assert elapsed < 2
    assert fake_tmux_scenario.typed() == []


@pytest.mark.parametrize(
    ("open_changes", "last_frame"), [({"mode": "control"}, "left"), ({}, "ended")]
)
def test_a_session_that_leaves_the_project_folder_is_left_only_for_a_connection_with_a_mode(
    make_watching_control_client, fake_tmux_scenario, tmp_path, open_changes, last_frame
):
    client = make_watching_control_client(CHECK_SECONDS)
    outside = tmp_path / "fora"
    outside.mkdir()

    with connect(client) as websocket:
        send_open(websocket, **open_changes)
        read_ready_and_the_screen(websocket)
        fake_tmux_scenario.update_session("api-dev", path=str(outside))
        frames = Frames(websocket).until(lambda f: False)

    assert frames.texts[-1] == {"type": last_frame}
    assert frames.closed_with == 1000


def test_a_failed_batch_is_told_once_without_text_and_never_sent_again(
    control_client, fake_tmux_scenario
):
    fake_tmux_scenario.update(send_failure={"stderr": "falhou", "code": 1})

    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        frames = read_ready_and_the_screen(websocket)
        send_input(websocket, "perdido")
        frames.until(lambda f: {"type": "input_failed"} in f.texts)
        fake_tmux_scenario.update(send_failure=None)
        send_input(websocket, "depois")
        wait_until(lambda: fake_tmux_scenario.typed() == ["depois"])
        assert frames.closed_with is None

    assert fake_tmux_scenario.typed() == ["depois"]
    assert frames.texts.count({"type": "input_failed"}) == 1


def test_keys_still_waiting_when_the_connection_closes_are_never_delivered(
    control_client, fake_tmux_scenario
):
    fake_tmux_scenario.update(send_delay=1)

    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        for data in ["um", "dois", "tres"]:
            send_input(websocket, data)
    time.sleep(2)

    assert fake_tmux_scenario.typed() == []


def test_a_new_connection_gets_nothing_of_what_the_old_one_typed(
    control_client, fake_tmux_scenario
):
    fake_tmux_scenario.update(send_delay=1)
    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        send_input(websocket, "da-antiga")
    fake_tmux_scenario.update(send_delay=0)

    with connect(control_client) as websocket:
        send_open(websocket, mode="control")
        read_ready_and_the_screen(websocket)
        send_input(websocket, "da-nova")
        wait_until(lambda: fake_tmux_scenario.typed())
        time.sleep(0.3)

    assert fake_tmux_scenario.typed() == ["da-nova"]


def test_a_restarted_server_with_another_token_refuses_the_old_access_and_takes_no_keys(
    config, control_client, fake_tmux, fake_tmux_scenario
):
    old_cookie = cookie_header(control_client)
    restarted = TerminalAccess(
        enabled=True, token="outro-token-" + "y" * 31, allowed_origins=LOCAL_ORIGINS, control=True
    )
    app = FastAPI()
    add_terminal_routes(app, config, restarted, Tmux(str(fake_tmux)))
    client = TestClient(app, base_url="http://127.0.0.1")
    headers = {**LOCAL_HEADERS, **old_cookie}

    assert old_cookie
    with client.websocket_connect("/terminals/ws", headers=headers) as websocket:
        send_open(websocket, mode="control")
        send_input(websocket, "sem-token-novo")
        frames = Frames(websocket).until(lambda f: False)
    time.sleep(0.3)

    assert frames.closed_with == 4401
    assert fake_tmux_scenario.typed() == []
