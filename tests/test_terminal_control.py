import json

import pytest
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


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"token": "errado"}, 4401),
        ({"token": ""}, 4401),
        ({"project": "nao-existe"}, 4404),
        ({"session": "nao-existe"}, 4404),
        ({"session": "site-dev"}, 4404),
        ({"project": "site"}, 4404),
    ],
)
def test_the_same_refusals_of_the_view_apply_to_the_control(
    control_client, fake_tmux_scenario, changes, code
):
    with connect(control_client) as websocket:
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
    with control_client.websocket_connect("/terminals/ws", headers=LOCAL_HEADERS) as websocket:
        send_open(websocket, mode="control", token="errado")
        closed = websocket.receive()

    assert closed == {"type": "websocket.close", "code": 4401, "reason": ""}
