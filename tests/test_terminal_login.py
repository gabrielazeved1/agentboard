import json
import time

import pytest
from conftest import (
    ACCESS_COOKIE,
    LOCAL_ORIGIN,
    LOCAL_ORIGINS,
    TERMINAL_TOKEN,
    FakeClock,
    access_cookie,
    sign_in,
)
from fastapi import FastAPI
from fastapi.testclient import TestClient
from terminal_ws import (  # noqa: F401  (time_limit é uma fixture automática)
    LOCAL_HEADERS,
    Frames,
    connect,
    open_message,
    read_ready_and_the_screen,
    time_limit,
)

from agentboard.logins import Logins
from agentboard.terminal_api import add_terminal_routes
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


# --- o acesso continua seguro (história 2) ---


@pytest.mark.parametrize("route", [ACCESS, SESSIONS])
@pytest.mark.parametrize(
    "headers",
    [
        {"Origin": "http://127.0.0.1:3000"},
        {"Origin": "http://localhost:3000"},
        {"Sec-Fetch-Site": "same-site"},
        {"Sec-Fetch-Site": "cross-site"},
    ],
)
def test_another_port_or_site_never_uses_the_access(terminal_client, route, headers):
    response = terminal_client.get(route, headers=headers)

    assert response.status_code == 403
    assert response.json() == {"detail": "origem não permitida"}


@pytest.mark.parametrize("route", [ACCESS, SESSIONS])
@pytest.mark.parametrize("headers", [{}, {"Sec-Fetch-Site": "same-origin"}])
def test_the_own_page_uses_the_access(terminal_client, route, headers):
    assert terminal_client.get(route, headers=headers).status_code == 200


def test_a_login_from_another_port_opens_nothing(signed_out_client):
    response = log_in(signed_out_client, headers={"Origin": "http://127.0.0.1:3000"})

    assert response.status_code == 403
    assert "set-cookie" not in response.headers


def test_a_form_of_another_site_cannot_log_in(signed_out_client):
    response = signed_out_client.post(
        LOGIN,
        content=f"token={TERMINAL_TOKEN}",
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Origin": "https://exemplo.com",
        },
    )

    assert response.status_code == 403
    assert "set-cookie" not in response.headers


@pytest.fixture
def clocks():
    return FakeClock(), FakeClock(start=1_800_000_000.0)


@pytest.fixture
def clocked_client(make_terminal_client, terminal_access, fake_tmux, clocks):
    logins = Logins(clock=clocks[0], wall_clock=clocks[1])
    return make_terminal_client(
        terminal_access, Tmux(str(fake_tmux)), signed_in=False, logins=logins
    )


def wrong(client):
    return log_in(client, json.dumps({"token": "errado"}))


def test_five_wrong_tokens_in_a_minute_lock_the_login_for_a_minute(clocked_client, clocks):
    for _ in range(4):
        assert wrong(clocked_client).status_code == 401
        clocks[0].advance(5)

    locked = wrong(clocked_client)

    assert locked.status_code == 429
    assert locked.headers["retry-after"] == "60"
    assert locked.headers["cache-control"] == "no-store"
    assert locked.json() == {"detail": "muitas tentativas", "retry_after": 60}
    assert "set-cookie" not in locked.headers


def test_while_locked_the_right_token_is_refused_too(clocked_client, clocks):
    for _ in range(5):
        wrong(clocked_client)
    clocks[0].advance(45)

    during = log_in(clocked_client)
    clocks[0].advance(15)
    after = log_in(clocked_client)

    assert during.status_code == 429
    assert during.json() == {"detail": "muitas tentativas", "retry_after": 15}
    assert during.headers["retry-after"] == "15"
    assert "set-cookie" not in during.headers
    assert after.status_code == 200


def test_a_malformed_login_does_not_count_as_a_wrong_token(clocked_client):
    for _ in range(4):
        wrong(clocked_client)
    for body in ["lixo", "{}", json.dumps({"token": 1})]:
        assert log_in(clocked_client, body).status_code == 400

    assert log_in(clocked_client).status_code == 200


def test_the_lock_does_not_end_the_accesses_already_open(clocked_client):
    sign_in(clocked_client)
    stranger = TestClient(clocked_client.app, base_url="http://127.0.0.1")

    for _ in range(5):
        wrong(stranger)

    assert clocked_client.get(ACCESS).status_code == 200
    assert clocked_client.get(SESSIONS).status_code == 200


def test_no_more_than_thirty_two_accesses_and_the_open_ones_go_on(clocked_client):
    first = TestClient(clocked_client.app, base_url="http://127.0.0.1")
    sign_in(first)
    for _ in range(31):
        sign_in(TestClient(clocked_client.app, base_url="http://127.0.0.1"))

    full = log_in(TestClient(clocked_client.app, base_url="http://127.0.0.1"))

    assert full.status_code == 503
    assert full.json() == {"detail": "muitos acessos abertos"}
    assert "set-cookie" not in full.headers
    assert first.get(ACCESS).status_code == 200


def test_no_answer_repeats_the_token_or_the_value_of_the_access(terminal_client, signed_out_client):
    value = access_cookie(terminal_client)
    answers = [
        terminal_client.get(ACCESS),
        terminal_client.get(SESSIONS),
        terminal_client.get("/terminals/sessions?project=nao-existe"),
        terminal_client.get(SESSIONS, headers={"Origin": "http://127.0.0.1:3000"}),
        signed_out_client.get(ACCESS),
        signed_out_client.get(SESSIONS, headers={"Authorization": f"Bearer {TERMINAL_TOKEN}"}),
        log_in(signed_out_client, json.dumps({"token": f"{TERMINAL_TOKEN}x"})),
        log_in(signed_out_client, json.dumps({"token": TERMINAL_TOKEN, "extra": value})),
        log_in(signed_out_client, headers={"Content-Type": "text/plain"}),
    ]

    for answer in answers:
        everything = answer.text + str(answer.headers)
        assert value not in everything
        assert TERMINAL_TOKEN not in everything


def test_a_form_from_the_own_page_is_refused_with_415(signed_out_client):
    response = signed_out_client.post(
        LOGIN,
        content=f"token={TERMINAL_TOKEN}",
        headers={"Content-Type": "application/x-www-form-urlencoded", "Origin": LOCAL_ORIGIN},
    )

    assert response.status_code == 415
    assert "set-cookie" not in response.headers


# --- sair (história 3) ---

LOGOUT = "/terminals/logout"


def log_out(client, headers=None):
    return client.post(LOGOUT, headers={**POST_HEADERS, **(headers or {})})


def send_input(websocket, data):
    websocket.send_text(json.dumps({"type": "input", "data": data}))


def wait_until(condition, seconds=3):
    deadline = time.monotonic() + seconds
    while not condition() and time.monotonic() < deadline:
        time.sleep(0.02)
    return condition()


def use_old_cookie(client, value):
    client.cookies.set(ACCESS_COOKIE, value, domain="127.0.0.1", path="/terminals")


def test_leaving_ends_the_access_and_erases_the_cookie(terminal_client, fake_tmux_scenario):
    old = access_cookie(terminal_client)

    response = log_out(terminal_client)

    assert response.status_code == 204
    assert response.content == b""
    assert response.headers["cache-control"] == "no-store"
    _, parts = cookie_parts(response)
    assert parts[0] in (f"{ACCESS_COOKIE}=", f'{ACCESS_COOKIE}=""')
    assert "max-age=0" in parts
    assert "path=/terminals" in parts
    use_old_cookie(terminal_client, old)
    assert terminal_client.get(ACCESS).status_code == 401
    assert terminal_client.get(SESSIONS).status_code == 401
    with connect(terminal_client) as websocket:
        websocket.send_text(json.dumps(open_message()))
        frames = Frames(websocket).until(lambda f: False)
    assert frames.closed_with == 4401
    assert fake_tmux_scenario.attached() == []


def test_leaving_without_an_access_answers_the_same(signed_out_client):
    response = log_out(signed_out_client)

    assert response.status_code == 204
    assert "max-age=0" in cookie_parts(response)[1]


@pytest.mark.parametrize(
    "headers",
    [
        {"Origin": "https://exemplo.com"},
        {"Origin": "http://127.0.0.1:3000"},
        {"Origin": "null"},
    ],
)
def test_leaving_from_another_origin_is_refused_and_the_access_goes_on(terminal_client, headers):
    response = log_out(terminal_client, headers)

    assert response.status_code == 403
    assert "set-cookie" not in response.headers
    assert terminal_client.get(ACCESS).status_code == 200


def test_leaving_without_an_origin_is_refused(terminal_client):
    response = terminal_client.post(LOGOUT)

    assert response.status_code == 403
    assert terminal_client.get(ACCESS).status_code == 200


# o cliente de teste aberto com `with` usa um laço só para o websocket e os pedidos, como o Uvicorn
@pytest.mark.parametrize("changes", [{}, {"mode": "view"}, {"mode": "control"}])
def test_leaving_closes_the_open_terminals_with_4410_at_once(control_client, changes):
    with control_client, connect(control_client) as websocket:
        websocket.send_text(json.dumps(open_message(**changes)))
        read_ready_and_the_screen(websocket)
        assert log_out(control_client).status_code == 204
        started = time.monotonic()
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == 4410
    assert time.monotonic() - started < 1


def test_a_key_sent_just_before_leaving_never_reaches_the_session(
    control_client, fake_tmux_scenario
):
    fake_tmux_scenario.update(send_delay=1)

    with control_client, connect(control_client) as websocket:
        websocket.send_text(json.dumps(open_message(mode="control")))
        read_ready_and_the_screen(websocket)
        send_input(websocket, "antes-de-sair")
        send_input(websocket, "na-fila")
        log_out(control_client)
        frames = Frames(websocket).until(lambda f: False)
    time.sleep(1.5)

    assert frames.closed_with == 4410
    assert fake_tmux_scenario.typed() == []


def test_entering_again_closes_the_terminals_of_the_old_access_with_4410(terminal_client):
    old = access_cookie(terminal_client)

    with terminal_client, connect(terminal_client) as websocket:
        websocket.send_text(json.dumps(open_message()))
        read_ready_and_the_screen(websocket)
        sign_in(terminal_client)
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == 4410
    use_old_cookie(terminal_client, old)
    assert terminal_client.get(ACCESS).status_code == 401


def test_leaving_in_one_browser_keeps_the_other_and_its_terminal(
    control_client, fake_tmux_scenario
):
    other = TestClient(control_client.app, base_url="http://127.0.0.1")
    sign_in(other)

    with control_client, other, connect(other) as websocket:
        websocket.send_text(json.dumps(open_message(mode="control")))
        read_ready_and_the_screen(websocket)
        assert log_out(control_client).status_code == 204
        send_input(websocket, "ainda-aqui")
        delivered = wait_until(lambda: fake_tmux_scenario.typed() == ["ainda-aqui"])
        assert other.get(ACCESS).status_code == 200

    assert delivered


# --- acesso vencido e servidor reiniciado (história 4) ---

EXPIRY_CHECK = 0.05


# o app só com as rotas de terminal, para conferir o vencimento a cada 0,05 s em vez de 1 s
@pytest.fixture
def expiring_client(config, control_access, fake_tmux, clocks):
    app = FastAPI()
    logins = Logins(clock=clocks[0], wall_clock=clocks[1])
    add_terminal_routes(
        app,
        config,
        control_access,
        Tmux(str(fake_tmux)),
        logins=logins,
        expiry_check_seconds=EXPIRY_CHECK,
    )
    client = TestClient(app, base_url="http://127.0.0.1")
    sign_in(client)
    return client


# a máquina que dormiu: o relógio de subida parou, e só o da parede andou
@pytest.mark.parametrize("which", [0, 1], ids=["monotonic", "wall"])
def test_an_open_terminal_closes_with_4402_when_the_access_expires(expiring_client, clocks, which):
    with connect(expiring_client) as websocket:
        websocket.send_text(json.dumps(open_message(mode="control")))
        read_ready_and_the_screen(websocket)
        clocks[which].advance(28_800)
        started = time.monotonic()
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == 4402
    assert time.monotonic() - started < 1


def test_an_open_terminal_stays_open_until_the_last_second(expiring_client, clocks):
    with expiring_client, connect(expiring_client) as websocket:
        websocket.send_text(json.dumps(open_message(mode="control")))
        read_ready_and_the_screen(websocket)
        clocks[0].advance(28_799)
        time.sleep(EXPIRY_CHECK * 4)
        send_input(websocket, "ainda-vale")
        clocks[0].advance(1)
        frames = Frames(websocket).until(lambda f: False)

    assert frames.closed_with == 4402


def test_a_key_waiting_when_the_access_expires_never_reaches_the_session(
    expiring_client, clocks, fake_tmux_scenario
):
    fake_tmux_scenario.update(send_delay=1)

    with connect(expiring_client) as websocket:
        websocket.send_text(json.dumps(open_message(mode="control")))
        read_ready_and_the_screen(websocket)
        send_input(websocket, "antes-de-vencer")
        send_input(websocket, "na-fila")
        clocks[0].advance(28_800)
        frames = Frames(websocket).until(lambda f: False)
    time.sleep(1.5)

    assert frames.closed_with == 4402
    assert fake_tmux_scenario.typed() == []


def test_after_expiring_nothing_answers_and_entering_again_counts_from_then(
    expiring_client, clocks
):
    clocks[0].advance(28_800)

    assert expiring_client.get(ACCESS).status_code == 401
    assert expiring_client.get(SESSIONS).status_code == 401
    assert sign_in(expiring_client).json() == {"expires_in": 28_800}
    clocks[0].advance(100)
    assert expiring_client.get(ACCESS).json() == {"expires_in": 28_700}


def test_a_restarted_server_refuses_the_old_access_everywhere(
    config, terminal_client, fake_tmux, fake_tmux_scenario
):
    old = access_cookie(terminal_client)
    restarted = TerminalAccess(
        enabled=True, token="outro-token-" + "y" * 31, allowed_origins=LOCAL_ORIGINS
    )
    app = FastAPI()
    add_terminal_routes(app, config, restarted, Tmux(str(fake_tmux)), logins=Logins())
    client = TestClient(app, base_url="http://127.0.0.1")
    use_old_cookie(client, old)

    assert client.get(ACCESS).status_code == 401
    assert client.get(SESSIONS).status_code == 401
    with connect(client) as websocket:
        websocket.send_text(json.dumps(open_message()))
        frames = Frames(websocket).until(lambda f: False)
    assert frames.closed_with == 4401
    assert fake_tmux_scenario.attached() == []
