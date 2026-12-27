import json
import re

import pytest
from conftest import (
    ACCESS_COOKIE,
    LOCAL_ORIGIN,
    LOCAL_ORIGINS,
    TERMINAL_TOKEN,
    FakeClock,
    access_cookie,
)
from starlette.testclient import WebSocketDenialResponse
from starlette.websockets import WebSocketDisconnect

from agentboard.logins import Logins
from agentboard.terminals import TerminalAccess
from agentboard.tmux import Tmux

SESSIONS = "/terminals/sessions"


def test_access_is_off_by_default():
    access = TerminalAccess()

    assert access.enabled is False
    assert access.token is None
    assert TerminalAccess.disabled() == access


def test_an_enabled_access_has_a_long_random_token_that_changes_each_time():
    first, second = TerminalAccess.enabled_for(8765), TerminalAccess.enabled_for(8765)

    assert first.enabled is True
    assert re.fullmatch(r"[A-Za-z0-9_-]{43}", first.token)
    assert first.token != second.token


def test_the_token_is_not_in_the_repr():
    access = TerminalAccess.enabled_for(8765)

    assert access.token not in repr(access)
    assert access.token not in str(access)


def test_only_the_exact_token_is_accepted():
    access = TerminalAccess(enabled=True, token="AbC_-123", allowed_origins=LOCAL_ORIGINS)

    assert access.accepts_token("AbC_-123") is True
    for wrong in ["", None, 123, ["AbC_-123"], b"AbC_-123", "AbC_-12", "abc_-123", "AbC_-1234"]:
        assert access.accepts_token(wrong) is False, wrong


def test_a_disabled_access_accepts_no_token():
    for candidate in ["", None, "qualquer"]:
        assert TerminalAccess.disabled().accepts_token(candidate) is False


def test_a_token_with_accents_does_not_raise():
    access = TerminalAccess(enabled=True, token="AbC", allowed_origins=LOCAL_ORIGINS)

    assert access.accepts_token("ação") is False


def test_only_the_local_origins_of_the_port_are_accepted():
    access = TerminalAccess.enabled_for(8765)

    assert access.accepts_origin("http://127.0.0.1:8765") is True
    assert access.accepts_origin("http://localhost:8765") is True
    for wrong in [
        "https://127.0.0.1:8765",
        "http://127.0.0.1:9999",
        "http://127.0.0.1",
        "http://127.0.0.1.evil.com:8765",
        "http://evil.com",
        "null",
        "",
        None,
    ]:
        assert access.accepts_origin(wrong) is False, wrong


def test_status_says_off_without_the_option(client):
    response = client.get("/terminals/status")

    assert response.status_code == 200
    assert response.json() == {"enabled": False}
    assert response.headers["cache-control"] == "no-store"


def test_status_says_on_without_asking_for_a_token(terminal_client):
    response = terminal_client.get("/terminals/status")

    assert response.status_code == 200
    assert response.json() == {"enabled": True}
    assert response.headers["cache-control"] == "no-store"


def test_sessions_are_refused_when_off_and_the_tmux_is_never_called(
    make_terminal_client, fake_tmux, fake_tmux_scenario
):
    client = make_terminal_client(TerminalAccess.disabled(), Tmux(str(fake_tmux)))

    response = client.get(f"{SESSIONS}?project=api", headers={"Origin": "http://127.0.0.1:8765"})

    assert response.status_code == 403
    assert response.json() == {"detail": "visualização desligada"}
    assert fake_tmux_scenario.calls() == []


# o token certo, mandado do jeito antigo (no cabeçalho), também não dá acesso
@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": f"Bearer {TERMINAL_TOKEN}"},
        {"Authorization": "Bearer errado"},
        {"Authorization": f"Basic {TERMINAL_TOKEN}"},
        {"Authorization": "Bearer "},
        {"Authorization": "Bearer"},
        {"Authorization": TERMINAL_TOKEN},
        {"Cookie": f"{ACCESS_COOKIE}=inventado"},
        {"Cookie": f"{ACCESS_COOKIE}={TERMINAL_TOKEN}"},
    ],
)
def test_sessions_without_a_valid_access_answer_401(signed_out_client, fake_tmux_scenario, headers):
    response = signed_out_client.get(f"{SESSIONS}?project=api", headers=headers)

    assert response.status_code == 401
    assert response.json() == {"detail": "sem acesso"}
    assert fake_tmux_scenario.calls() == []


def test_sessions_with_an_access_ended_by_leaving_answer_401(terminal_client, fake_tmux_scenario):
    old = access_cookie(terminal_client)
    terminal_client.post("/terminals/logout", headers={"Origin": LOCAL_ORIGIN})

    response = terminal_client.get(
        f"{SESSIONS}?project=api", headers={"Cookie": f"{ACCESS_COOKIE}={old}"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "sem acesso"}
    assert fake_tmux_scenario.calls() == []


def test_sessions_with_an_expired_access_answer_401(
    make_terminal_client, terminal_access, fake_tmux, fake_tmux_scenario
):
    monotonic = FakeClock()
    logins = Logins(clock=monotonic, wall_clock=FakeClock(start=1_800_000_000.0))
    client = make_terminal_client(terminal_access, Tmux(str(fake_tmux)), logins=logins)
    monotonic.advance(28_800)

    response = client.get(f"{SESSIONS}?project=api")

    assert response.status_code == 401
    assert response.json() == {"detail": "sem acesso"}
    assert fake_tmux_scenario.calls() == []


@pytest.mark.parametrize(
    "headers",
    [
        {"Origin": "https://exemplo.com"},
        {"Origin": "http://127.0.0.1:3000"},
        {"Origin": "http://localhost:3000"},
        {"Sec-Fetch-Site": "same-site"},
        {"Sec-Fetch-Site": "cross-site"},
        {"Sec-Fetch-Site": "none"},
        {"Origin": "http://127.0.0.1:8765", "Sec-Fetch-Site": "same-site"},
    ],
)
def test_sessions_from_another_site_are_refused_even_with_a_valid_access(
    terminal_client, fake_tmux_scenario, headers
):
    response = terminal_client.get(f"{SESSIONS}?project=api", headers=headers)

    assert response.status_code == 403
    assert response.json() == {"detail": "origem não permitida"}
    assert fake_tmux_scenario.calls() == []


@pytest.mark.parametrize(
    "headers",
    [
        {"Origin": "http://127.0.0.1:8765"},
        {"Origin": "http://localhost:8765"},
        {},
        {"Sec-Fetch-Site": "same-origin"},
        {"Origin": "http://127.0.0.1:8765", "Sec-Fetch-Site": "same-origin"},
    ],
)
def test_sessions_from_the_own_page_or_without_origin_go_on(terminal_client, headers):
    assert terminal_client.get(f"{SESSIONS}?project=api", headers=headers).status_code == 200


def test_sessions_with_a_host_that_is_not_local_answer_400(terminal_client):
    response = terminal_client.get(f"{SESSIONS}?project=api", headers={"Host": "evil.com"})

    assert response.status_code == 400


def test_an_unknown_project_answers_404_with_a_valid_access(terminal_client):
    response = terminal_client.get(f"{SESSIONS}?project=nao-existe")

    assert response.status_code == 404
    assert response.json() == {"detail": "projeto não encontrado"}


def test_sessions_without_the_project_parameter_answer_404(terminal_client):
    response = terminal_client.get(SESSIONS)

    assert response.status_code == 404
    assert response.json() == {"detail": "projeto não encontrado"}


def test_the_checks_go_in_a_fixed_order(make_terminal_client, terminal_access, fake_tmux):
    off = make_terminal_client(TerminalAccess.disabled(), Tmux(str(fake_tmux)))
    on = make_terminal_client(terminal_access, Tmux(str(fake_tmux)), signed_in=False)
    bad_origin = {"Origin": "https://exemplo.com"}

    assert off.get(f"{SESSIONS}?project=api", headers=bad_origin).json() == {
        "detail": "visualização desligada"
    }
    assert on.get(f"{SESSIONS}?project=api", headers=bad_origin).json() == {
        "detail": "origem não permitida"
    }
    assert on.get(
        f"{SESSIONS}?project=api", headers={"Origin": "http://127.0.0.1:8765"}
    ).json() == {"detail": "sem acesso"}
    assert (
        on.get(f"{SESSIONS}?project=nao-existe", headers=bad_origin).json()["detail"]
        == "origem não permitida"
    )


def test_sessions_list_only_the_ones_of_the_project_in_the_order_of_the_tmux(
    terminal_client, api_dir, tmp_path
):
    response = terminal_client.get(f"{SESSIONS}?project=api")

    assert response.status_code == 200
    assert response.json() == {
        "tmux": "ok",
        "sessions": [
            {"name": "api-dev", "columns": 200, "rows": 50},
            {"name": "api-testes", "columns": 120, "rows": 40},
        ],
    }
    assert response.headers["cache-control"] == "no-store"
    assert str(api_dir) not in response.text
    assert str(tmp_path) not in response.text


def test_sessions_of_another_project_do_not_leak(terminal_client):
    response = terminal_client.get(f"{SESSIONS}?project=site")

    assert [s["name"] for s in response.json()["sessions"]] == ["site-dev"]


def test_sessions_without_a_tmux_server(terminal_client, fake_tmux_scenario):
    fake_tmux_scenario.update(server=False)

    response = terminal_client.get(f"{SESSIONS}?project=api")

    assert response.status_code == 200
    assert response.json() == {"tmux": "no_server", "sessions": []}


def test_sessions_with_an_old_tmux(terminal_client, fake_tmux_scenario):
    fake_tmux_scenario.update(version="tmux 3.1")

    response = terminal_client.get(f"{SESSIONS}?project=api")

    assert response.json() == {"tmux": "old", "sessions": []}


def test_sessions_without_the_tmux_program(make_terminal_client, terminal_access):
    client = make_terminal_client(terminal_access, Tmux(None))

    response = client.get(f"{SESSIONS}?project=api")

    assert response.json() == {"tmux": "missing", "sessions": []}


def test_the_error_bodies_never_repeat_the_request(terminal_client, signed_out_client):
    attack = "<script>alert(1)</script>"
    secret = "SEGREDO-NAO-REPETIR"
    value = access_cookie(terminal_client)

    answers = [
        terminal_client.get(f"{SESSIONS}?project={attack}"),
        signed_out_client.get(
            f"{SESSIONS}?project={attack}", headers={"Authorization": f"Bearer {secret}"}
        ),
        signed_out_client.get(
            f"{SESSIONS}?project={attack}", headers={"Cookie": f"{ACCESS_COOKIE}={secret}"}
        ),
        terminal_client.get(f"{SESSIONS}?project=api", headers={"Origin": f"https://{secret}.com"}),
    ]

    for answer in answers:
        assert attack not in answer.text
        assert secret not in answer.text
        assert value not in answer.text
        assert value not in str(answer.headers)
        assert "script" not in answer.text


ORIGIN = "http://127.0.0.1:8765"
# o cliente de teste manda "testserver" como host nos websockets, e o filtro de host o recusaria
HOST = {"host": "127.0.0.1"}
REFUSED_HANDSHAKE = (WebSocketDisconnect, WebSocketDenialResponse)


def open_text():
    return json.dumps({"type": "open", "project": "api", "session": "api-dev"})


def test_the_websocket_is_refused_when_off_and_the_tmux_is_never_called(
    make_terminal_client, fake_tmux, fake_tmux_scenario
):
    client = make_terminal_client(TerminalAccess.disabled(), Tmux(str(fake_tmux)))

    with pytest.raises(REFUSED_HANDSHAKE):
        with client.websocket_connect("/terminals/ws", headers={**HOST, "origin": ORIGIN}):
            pass

    assert fake_tmux_scenario.calls() == []


@pytest.mark.parametrize(
    "origin",
    [None, "https://exemplo.com", "http://127.0.0.1.evil.com", "null", "http://127.0.0.1:9999"],
)
def test_the_websocket_handshake_is_refused_without_a_good_origin(
    terminal_client, fake_tmux_scenario, origin
):
    headers = dict(HOST) if origin is None else {**HOST, "origin": origin}

    with pytest.raises(REFUSED_HANDSHAKE):
        with terminal_client.websocket_connect("/terminals/ws", headers=headers):
            pass

    assert fake_tmux_scenario.calls() == []


def test_the_websocket_with_a_host_that_is_not_local_is_refused(terminal_client):
    with pytest.raises(REFUSED_HANDSHAKE):
        with terminal_client.websocket_connect(
            "/terminals/ws", headers={"origin": ORIGIN, "host": "evil.com"}
        ):
            pass


@pytest.mark.parametrize("origin", ["http://127.0.0.1:8765", "http://localhost:8765"])
def test_the_websocket_handshake_goes_on_with_the_pages_own_origin(terminal_client, origin):
    with terminal_client.websocket_connect(
        "/terminals/ws", headers={**HOST, "origin": origin}
    ) as socket:
        # sem o cookie do acesso, a conversa chega até a conferência dele
        socket.send_text(open_text())
        closed = socket.receive()

    assert closed == {"type": "websocket.close", "code": 4401, "reason": ""}


def test_the_refused_handshake_does_not_repeat_the_request(terminal_client):
    headers = {**HOST, "origin": "https://SEGREDO-NAO-REPETIR.com"}

    with pytest.raises(REFUSED_HANDSHAKE) as refused:
        with terminal_client.websocket_connect("/terminals/ws", headers=headers):
            pass

    assert "SEGREDO-NAO-REPETIR" not in repr(refused.value)
    assert "SEGREDO-NAO-REPETIR" not in getattr(refused.value, "reason", "")


def test_the_control_is_off_by_default_and_when_disabled():
    assert TerminalAccess().control is False
    assert TerminalAccess.disabled().control is False


def test_enabled_for_turns_the_control_on_only_when_asked():
    assert TerminalAccess.enabled_for(8765).control is False
    with_control = TerminalAccess.enabled_for(8765, control=True)
    assert with_control.enabled is True
    assert with_control.control is True


def test_the_control_without_the_view_is_refused():
    with pytest.raises(ValueError):
        TerminalAccess(control=True)


def test_the_control_is_not_in_the_repr():
    assert "control" not in repr(TerminalAccess.enabled_for(8765, control=True))
