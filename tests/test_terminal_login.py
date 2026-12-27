import json

import pytest
from conftest import (
    ACCESS_COOKIE,
    LOCAL_ORIGIN,
    TERMINAL_TOKEN,
    FakeClock,
    access_cookie,
    sign_in,
)
from fastapi.testclient import TestClient
from terminal_ws import LOCAL_HEADERS, Frames, connect, open_message, read_ready_and_the_screen

from agentboard.logins import Logins
from agentboard.terminals import TerminalAccess
from agentboard.tmux import Tmux

LOGIN = "/terminals/login"
ACCESS = "/terminals/access"
SESSIONS = "/terminals/sessions?project=api"
POST_HEADERS = {"Origin": LOCAL_ORIGIN}


def log_in(client, body=None, headers=None, **options):
    if body is None:
        body = json.dumps({"token": TERMINAL_TOKEN})
    return client.post(
        LOGIN,
        content=body,
        headers={"Content-Type": "application/json", **POST_HEADERS, **(headers or {})},
        **options,
    )


def cookie_parts(response):
    header = response.headers["set-cookie"]
    return header, [part.strip().lower() for part in header.split(";")]


# --- entrar ---


def test_the_right_token_opens_an_access_in_a_cookie_the_page_cannot_read(signed_out_client):
    response = log_in(signed_out_client)

    assert response.status_code == 200
    assert response.json() == {"expires_in": 28_800}
    assert response.headers["cache-control"] == "no-store"
    header, parts = cookie_parts(response)
    value = access_cookie(signed_out_client)
    assert parts[0] == f"{ACCESS_COOKIE}={value}".lower()
    assert len(value) == 43
    assert "max-age=28800" in parts
    assert "path=/terminals" in parts
    assert "httponly" in parts
    assert "samesite=strict" in parts
    assert not any(part.startswith("domain") for part in parts)
    assert "secure" not in parts
    assert value not in response.text
    assert TERMINAL_TOKEN not in response.text
    assert TERMINAL_TOKEN not in header


def test_spaces_and_line_breaks_around_the_token_are_ignored(signed_out_client):
    response = log_in(signed_out_client, json.dumps({"token": f"  {TERMINAL_TOKEN}\n"}))

    assert response.status_code == 200


def test_a_wrong_token_opens_nothing(signed_out_client):
    response = log_in(signed_out_client, json.dumps({"token": "errado"}))

    assert response.status_code == 401
    assert response.json() == {"detail": "token inválido"}
    assert "set-cookie" not in response.headers
    assert access_cookie(signed_out_client) is None


@pytest.mark.parametrize(
    "body",
    [
        "isto não é json",
        "[]",
        "null",
        "{}",
        json.dumps({"token": 1}),
        json.dumps({"token": None}),
        json.dumps({"token": [TERMINAL_TOKEN]}),
        json.dumps({"token": TERMINAL_TOKEN, "a": 1}),
        json.dumps({"token": "x" * 1100}),
        b"\xff\xfe",
    ],
)
def test_a_malformed_login_answers_400_and_opens_nothing(signed_out_client, body):
    response = log_in(signed_out_client, body)

    assert response.status_code == 400
    assert response.json() == {"detail": "pedido inválido"}
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize(
    "content_type",
    ["text/plain", "application/x-www-form-urlencoded", "multipart/form-data", ""],
)
def test_a_login_that_is_not_json_answers_415(signed_out_client, content_type):
    response = log_in(signed_out_client, headers={"Content-Type": content_type})

    assert response.status_code == 415
    assert response.json() == {"detail": "pedido inválido"}
    assert "set-cookie" not in response.headers


def test_json_with_a_charset_is_still_json(signed_out_client):
    response = log_in(
        signed_out_client, headers={"Content-Type": "application/json; charset=utf-8"}
    )

    assert response.status_code == 200


@pytest.mark.parametrize("origin", [None, "https://exemplo.com", "null"])
def test_a_login_without_the_pages_own_origin_is_refused(signed_out_client, origin):
    headers = {"Content-Type": "application/json"}
    if origin is not None:
        headers["Origin"] = origin
    response = signed_out_client.post(
        LOGIN, content=json.dumps({"token": TERMINAL_TOKEN}), headers=headers
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "origem não permitida"}
    assert "set-cookie" not in response.headers


def test_a_login_with_the_view_off_is_refused(make_terminal_client, fake_tmux):
    client = make_terminal_client(TerminalAccess.disabled(), Tmux(str(fake_tmux)))

    response = log_in(client)

    assert response.status_code == 403
    assert response.json() == {"detail": "visualização desligada"}
    assert "set-cookie" not in response.headers


def test_the_login_checks_go_in_a_fixed_order(make_terminal_client, fake_tmux, terminal_access):
    off = make_terminal_client(TerminalAccess.disabled(), Tmux(str(fake_tmux)))
    on = make_terminal_client(terminal_access, Tmux(str(fake_tmux)), signed_in=False)
    bad_origin = {"Origin": "https://exemplo.com"}

    assert log_in(off, "lixo", headers=bad_origin).status_code == 403
    assert log_in(on, "lixo", headers=bad_origin).json() == {"detail": "origem não permitida"}
    assert log_in(on, "lixo", headers={"Content-Type": "text/plain"}).status_code == 415
    assert log_in(on, "lixo").json() == {"detail": "pedido inválido"}


# --- o acesso no lugar do token ---


def test_the_access_says_how_long_it_lasts(make_terminal_client, terminal_access, fake_tmux):
    monotonic, wall = FakeClock(), FakeClock(start=1_800_000_000.0)
    logins = Logins(clock=monotonic, wall_clock=wall)
    client = make_terminal_client(terminal_access, Tmux(str(fake_tmux)), logins=logins)

    response = client.get(ACCESS)
    monotonic.advance(600.5)
    later = client.get(ACCESS)

    assert response.status_code == 200
    assert response.json() == {"expires_in": 28_800}
    assert response.headers["cache-control"] == "no-store"
    assert later.json() == {"expires_in": 28_199}


@pytest.mark.parametrize("cookie", [None, "inventado", ""])
def test_without_a_valid_access_there_is_no_access(signed_out_client, cookie):
    if cookie is not None:
        signed_out_client.cookies.set(ACCESS_COOKIE, cookie, domain="127.0.0.1", path="/terminals")

    response = signed_out_client.get(ACCESS)

    assert response.status_code == 401
    assert response.json() == {"detail": "sem acesso"}
    assert response.headers["cache-control"] == "no-store"


def test_the_sessions_open_with_the_access(terminal_client):
    response = terminal_client.get(SESSIONS)

    assert response.status_code == 200
    assert [s["name"] for s in response.json()["sessions"]] == ["api-dev", "api-testes"]


def test_the_token_alone_no_longer_lists_the_sessions(signed_out_client, fake_tmux_scenario):
    response = signed_out_client.get(
        SESSIONS, headers={"Authorization": f"Bearer {TERMINAL_TOKEN}"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "sem acesso"}
    assert fake_tmux_scenario.calls() == []


def test_entering_again_gives_a_new_access_and_ends_the_old_one(terminal_client):
    old = access_cookie(terminal_client)

    sign_in(terminal_client)
    new = access_cookie(terminal_client)

    assert new != old
    assert terminal_client.get(ACCESS).status_code == 200
    terminal_client.cookies.set(ACCESS_COOKIE, old, domain="127.0.0.1", path="/terminals")
    assert terminal_client.get(ACCESS).status_code == 401


def test_two_browsers_have_two_accesses(make_terminal_client, terminal_access, fake_tmux):
    first = make_terminal_client(terminal_access, Tmux(str(fake_tmux)))
    second = TestClient(first.app, base_url="http://127.0.0.1")

    sign_in(second)

    assert access_cookie(first) != access_cookie(second)
    assert first.get(ACCESS).status_code == 200
    assert second.get(ACCESS).status_code == 200


# --- o websocket com o acesso ---


def test_the_websocket_opens_with_the_cookie_of_the_access(terminal_client):
    with connect(terminal_client) as websocket:
        websocket.send_text(json.dumps(open_message()))
        frames = read_ready_and_the_screen(websocket)

    assert frames.texts[0]["type"] == "ready"


@pytest.mark.parametrize("cookie", [None, "inventado"])
def test_the_websocket_without_a_valid_access_closes_with_4401(
    signed_out_client, fake_tmux_scenario, cookie
):
    headers = dict(LOCAL_HEADERS)
    if cookie is not None:
        headers["cookie"] = f"{ACCESS_COOKIE}={cookie}"

    with signed_out_client.websocket_connect("/terminals/ws", headers=headers) as websocket:
        websocket.send_text(json.dumps(open_message()))
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == 4401
    assert frames.texts == []
    assert fake_tmux_scenario.attached() == []


def test_the_old_open_message_with_the_token_closes_with_4400(terminal_client, fake_tmux_scenario):
    with connect(terminal_client) as websocket:
        websocket.send_text(json.dumps(open_message(token=TERMINAL_TOKEN)))
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == 4400
    assert fake_tmux_scenario.attached() == []
