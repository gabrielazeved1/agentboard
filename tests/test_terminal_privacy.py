import json
import logging
import os
import time
from pathlib import Path

from conftest import LOCAL_ORIGINS, TERMINAL_TOKEN, access_cookie, cookie_header, sign_in
from fastapi.testclient import TestClient
from terminal_ws import Frames, time_limit  # noqa: F401  (time_limit é uma fixture automática)

from agentboard.api import create_app
from agentboard.keyboard import KeyDelivery
from agentboard.logins import MAX_WRONG, Logins
from agentboard.terminals import TerminalAccess
from agentboard.tmux import Tmux

MARCADOR = "MARCADOR-NAO-GRAVAR"
ORIGIN = "http://127.0.0.1:8765"
LOCAL_HEADERS = {"origin": ORIGIN, "host": "127.0.0.1"}
LOGIN_HEADERS = {"origin": ORIGIN, "content-type": "application/json"}


def files_under(*folders):
    found = {}
    for folder in folders:
        for path in Path(folder).rglob("*"):
            if path.is_file():
                found[path] = path.read_bytes()
    return found


def open_message(**changes):
    return json.dumps(
        {
            "type": "open",
            "project": "api",
            "session": "api-dev",
            **changes,
        }
    )


def read_until_the_marker(websocket):
    received = b""
    while MARCADOR.encode() not in received:
        message = websocket.receive()
        if message.get("bytes") is not None:
            received += message["bytes"]
    return received


def log_in_with(client, token):
    return client.post("/terminals/login", json={"token": token}, headers=LOGIN_HEADERS)


def go_through_the_whole_flow(client, logins, fake_tmux_scenario, api_dir):
    """percorre o fluxo inteiro e devolve tudo o que voltou por HTTP, como texto, o valor do
    cookie e o acesso, guardados antes de sair"""
    answers = []
    # outro navegador, no mesmo servidor, sem acesso
    stranger = TestClient(client.app, base_url="http://127.0.0.1")

    def keep(response):
        answers.append(response.text)
        answers.append(str(response.headers))

    keep(client.get("/terminals/status"))
    keep(client.get("/terminals/access"))
    keep(log_in_with(client, "token-errado"))
    # o Set-Cookie da entrada é o único lugar onde o valor do acesso pode estar
    answers.append(sign_in(client).text)
    cookie = access_cookie(client)
    login = logins.find(cookie)
    keep(client.get("/terminals/access"))
    keep(client.get("/terminals/sessions?project=api"))
    keep(client.get("/terminals/sessions?project=site"))
    # recusas de cada tipo
    keep(stranger.get("/terminals/sessions?project=api"))
    keep(stranger.get("/terminals/access"))
    keep(client.get("/terminals/sessions?project=api", headers={"origin": "https://x.com"}))
    keep(client.get("/terminals/sessions?project=api", headers={"sec-fetch-site": "same-site"}))
    keep(client.get("/terminals/sessions?project=api", headers={"host": "evil.com"}))
    keep(client.get("/terminals/sessions?project=nao-existe"))
    keep(
        stranger.get(
            "/terminals/sessions?project=api",
            headers={"authorization": f"Bearer {TERMINAL_TOKEN}"},
        )
    )
    keep(client.post("/terminals/login", content="lixo", headers=LOGIN_HEADERS))

    own_headers = {**LOCAL_HEADERS, **cookie_header(client)}
    with client.websocket_connect("/terminals/ws", headers=own_headers) as websocket:
        websocket.send_text(open_message())
        read_until_the_marker(websocket)
        websocket.send_text("o que o usuário digitou")
    for headers, refused in (
        (LOCAL_HEADERS, open_message()),
        (own_headers, open_message(token=TERMINAL_TOKEN)),
        (own_headers, open_message(session="nao-existe")),
        (own_headers, open_message(project="nao-existe")),
        (own_headers, "isto não é json"),
    ):
        with client.websocket_connect("/terminals/ws", headers=headers) as websocket:
            websocket.send_text(refused)
            websocket.receive()
    # tentativas erradas até travar, e o token certo durante a trava
    for _ in range(MAX_WRONG):
        keep(log_in_with(stranger, f"errado-{MARCADOR}"))
    keep(log_in_with(stranger, TERMINAL_TOKEN))
    # um erro forçado no tmux cujo texto de erro traz o marcador, o token e a pasta
    fake_tmux_scenario.update(
        list_failure={
            "stderr": f"{MARCADOR} {TERMINAL_TOKEN} {api_dir}",
            "code": 9,
        }
    )
    keep(client.get("/terminals/sessions?project=api"))
    # sair, e sair de novo sem acesso: o cookie apagado é a única coisa que volta
    keep(client.post("/terminals/logout", headers=LOGIN_HEADERS))
    keep(client.post("/terminals/logout", headers=LOGIN_HEADERS))
    keep(client.get("/terminals/access"))
    return answers, cookie, login


def test_terminal_content_and_the_token_never_reach_disk_logs_screen_or_answers(
    config, tracker, fake_tmux, fake_tmux_scenario, api_dir, tmp_path, caplog, capsys, monkeypatch
):
    fake_tmux_scenario.update(attach_output=[f"{MARCADOR}\r\n", "tamanho {columns}x{rows}\r\n"])
    scenario_file = fake_tmux_scenario.path
    access = TerminalAccess(enabled=True, token=TERMINAL_TOKEN, allowed_origins=frozenset({ORIGIN}))
    # a linha do token entregue à tela é a única exceção: o teste a injeta e a lê
    shown_on_screen = []
    logins = Logins()
    app = create_app(
        config,
        tracker,
        write=shown_on_screen.append,
        access=access,
        tmux=Tmux(str(fake_tmux)),
        logins=logins,
    )
    cwd = Path.cwd()
    before = files_under(tmp_path, cwd / "src", cwd / "tests")
    before_in_cwd = {path.name for path in cwd.iterdir()}
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "casa")

    with caplog.at_level(logging.DEBUG):
        with TestClient(app, base_url="http://127.0.0.1") as client:
            answers, cookie, login = go_through_the_whole_flow(
                client, logins, fake_tmux_scenario, api_dir
            )
            assert logins.find(cookie) is None

    printed = capsys.readouterr()
    after = files_under(tmp_path, cwd / "src", cwd / "tests")
    changed_files = {
        path: content
        for path, content in after.items()
        if path != scenario_file and before.get(path) != content
    }
    assert cookie is not None and login is not None
    secrets = [MARCADOR, TERMINAL_TOKEN, cookie]
    everywhere = {
        "respostas HTTP": "\n".join(answers),
        "log": caplog.text,
        "stdout": printed.out,
        "stderr": printed.err,
        "repr do acesso": repr(access) + str(access),
        "repr dos acessos": repr(logins) + str(logins) + repr(login) + str(login),
        "estado do app": repr(vars(app.state)),
        "tela": "\n".join(shown_on_screen),
    }
    for place, text in everywhere.items():
        for secret in secrets:
            assert secret not in text, f"{secret} em {place}"
        assert str(api_dir) not in text, f"a pasta do projeto em {place}"
    for path, content in changed_files.items():
        for secret in secrets:
            assert secret.encode() not in content, f"{secret} em {path}"
        assert str(api_dir).encode() not in content, f"a pasta do projeto em {path}"
    assert {path.name for path in cwd.iterdir()} == before_in_cwd
    assert not [p for p in after if p not in before and "casa" in p.parts]


def test_the_token_line_is_the_only_place_that_has_the_token_on_the_screen(
    config, tracker, fake_tmux, fake_tmux_scenario
):
    from datetime import datetime

    from agentboard.display import render

    notice = f"Terminais ao vivo ligados. Abra: {ORIGIN}/#token={TERMINAL_TOKEN}"

    with_notice = render({}, now=datetime(2026, 1, 1), notice=notice)
    without_notice = render({}, now=datetime(2026, 1, 1))

    assert TERMINAL_TOKEN in with_notice
    assert TERMINAL_TOKEN not in without_notice


def test_a_tmux_that_fails_never_shows_its_error_text_to_the_browser(
    config, tracker, fake_tmux, fake_tmux_scenario, api_dir, caplog
):
    fake_tmux_scenario.update(
        list_failure={"stderr": f"{MARCADOR} {TERMINAL_TOKEN} {api_dir}", "code": 9}
    )
    access = TerminalAccess(enabled=True, token=TERMINAL_TOKEN, allowed_origins=frozenset({ORIGIN}))
    app = create_app(
        config, tracker, write=lambda text: None, access=access, tmux=Tmux(str(fake_tmux))
    )

    with caplog.at_level(logging.DEBUG), TestClient(app, base_url="http://127.0.0.1") as client:
        sign_in(client)
        response = client.get("/terminals/sessions?project=api")

    assert response.status_code == 200
    assert response.json() == {"tmux": "no_server", "sessions": []}
    for secret in (MARCADOR, TERMINAL_TOKEN, str(api_dir)):
        assert secret not in response.text + caplog.text


def test_the_flow_touches_no_file_outside_the_test_folders(
    config, tracker, fake_tmux, fake_tmux_scenario, tmp_path
):
    access = TerminalAccess(enabled=True, token=TERMINAL_TOKEN, allowed_origins=frozenset({ORIGIN}))
    app = create_app(
        config, tracker, write=lambda text: None, access=access, tmux=Tmux(str(fake_tmux))
    )
    here = {name for name in os.listdir(Path.cwd())}

    with TestClient(app, base_url="http://127.0.0.1") as client:
        client.get("/terminals/status")
        sign_in(client)
        client.get("/terminals/sessions?project=api")

    assert {name for name in os.listdir(Path.cwd())} == here


# --- feature 006: o que se digita nunca é gravado ---

TYPED = "MARCADOR-DIGITADO-NAO-GRAVAR"
FAKE_PASSWORD = "senha-falsa-Xy9!"


def input_text(data):
    return json.dumps({"type": "input", "data": data})


def wait_until(condition, seconds=3):
    deadline = time.monotonic() + seconds
    while not condition() and time.monotonic() < deadline:
        time.sleep(0.02)
    return condition()


def open_for_typing(client, frames_seen, **changes):
    headers = {**LOCAL_HEADERS, **cookie_header(client)}
    websocket = client.websocket_connect("/terminals/ws", headers=headers)
    socket = websocket.__enter__()
    socket.send_text(open_message(mode="control", **changes))
    frames = Frames(socket).until(lambda f: len(f.texts) >= 2 and b"tamanho" in f.data)
    frames_seen.append(frames)
    return websocket, socket, frames


def type_through_every_failure(client, scenario, frames_seen):
    # digitado aos pedaços, colado de uma vez e uma senha, numa sessão que recebe
    websocket, socket, frames = open_for_typing(client, frames_seen)
    for piece in ["MARCADOR-", "DIGITADO-", "NAO-GRAVAR\r"]:
        socket.send_text(input_text(piece))
    socket.send_text(input_text(f"\x1b[200~{TYPED}\n{FAKE_PASSWORD}\x1b[201~"))
    assert wait_until(lambda: FAKE_PASSWORD in "".join(scenario.typed()))
    websocket.__exit__(None, None, None)

    # o tmux falha e o erro dele traz o texto, o token e a senha
    scenario.update(send_failure={"stderr": f"{TYPED} {TERMINAL_TOKEN} {FAKE_PASSWORD}", "code": 1})
    websocket, socket, frames = open_for_typing(client, frames_seen)
    socket.send_text(input_text(TYPED))
    frames.until(lambda f: {"type": "input_failed"} in f.texts)
    websocket.__exit__(None, None, None)
    scenario.update(send_failure=None)

    # a sessão some no meio
    websocket, socket, frames = open_for_typing(client, frames_seen, session="api-testes")
    scenario.remove_session("api-testes")
    socket.send_text(input_text(TYPED))
    frames.until(lambda f: {"type": "input_failed"} in f.texts)
    websocket.__exit__(None, None, None)

    # a conexão fecha com texto ainda na fila
    scenario.update(send_delay=1)
    websocket, socket, frames = open_for_typing(client, frames_seen)
    socket.send_text(input_text(TYPED))
    socket.send_text(input_text(FAKE_PASSWORD))
    websocket.__exit__(None, None, None)


def test_what_is_typed_and_the_token_never_reach_disk_logs_screen_or_frames(
    config, tracker, fake_tmux, fake_tmux_scenario, api_dir, tmp_path, caplog, capsys, monkeypatch
):
    access = TerminalAccess(
        enabled=True, token=TERMINAL_TOKEN, allowed_origins=LOCAL_ORIGINS, control=True
    )
    shown_on_screen = []
    app = create_app(
        config, tracker, write=shown_on_screen.append, access=access, tmux=Tmux(str(fake_tmux))
    )
    cwd = Path.cwd()
    before = files_under(tmp_path, cwd / "src", cwd / "tests")
    before_in_cwd = {path.name for path in cwd.iterdir()}
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "casa")
    frames_seen = []

    with caplog.at_level(logging.DEBUG):
        with TestClient(app, base_url="http://127.0.0.1") as client:
            stranger = TestClient(app, base_url="http://127.0.0.1")
            wrong = log_in_with(client, f"errado-{TYPED}")
            sign_in(client)
            cookie = access_cookie(client)
            type_through_every_failure(client, fake_tmux_scenario, frames_seen)
            # outro navegador erra até travar, com o texto digitado no lugar do token
            tries = [log_in_with(stranger, f"{TYPED}-{n}") for n in range(MAX_WRONG)]
            tries.append(log_in_with(stranger, TERMINAL_TOKEN))
            left = client.post("/terminals/logout", headers=LOGIN_HEADERS)
            answers = [client.get("/terminals/status").text, client.get("/state").text]
            answers += [f"{r.text}\n{r.headers}" for r in [wrong, *tries, left]]

    printed = capsys.readouterr()
    after = files_under(tmp_path, cwd / "src", cwd / "tests")
    # o tmux falso faz o papel do painel: ele anota o que recebeu para o teste provar a entrega.
    # o que se confere aqui é o que o servidor grava, e o servidor não grava nada
    stand_ins = {fake_tmux_scenario.path, fake_tmux_scenario.log_path}
    changed_files = {
        path: content
        for path, content in after.items()
        if path not in stand_ins and before.get(path) != content
    }
    delivery = KeyDelivery(None, "api-dev", None, None)
    delivery.put(TYPED)
    everywhere = {
        "respostas HTTP": "\n".join(answers),
        "log": caplog.text,
        "stdout": printed.out,
        "stderr": printed.err,
        "repr do acesso": repr(access) + str(access),
        "repr da entrega": repr(delivery) + str(delivery),
        "estado do app": repr(vars(app.state)),
        "tela": "\n".join(shown_on_screen),
        "quadros de texto": json.dumps([frames.texts for frames in frames_seen]),
        "quadros binários": b"".join(frames.data for frames in frames_seen).decode(
            errors="replace"
        ),
    }
    for place, text in everywhere.items():
        for secret in (TYPED, FAKE_PASSWORD, TERMINAL_TOKEN, cookie):
            assert secret not in text, f"{secret} em {place}"
    for path, content in changed_files.items():
        for secret in (TYPED, FAKE_PASSWORD, TERMINAL_TOKEN, cookie):
            assert secret.encode() not in content, f"{secret} em {path}"
    assert {path.name for path in cwd.iterdir()} == before_in_cwd
    assert wrong.status_code == 401
    assert tries[-1].status_code == 429
    assert left.status_code == 204
    assert {"type": "input_failed"} in frames_seen[1].texts
    assert all(
        set(text) == {"type"}
        for f in frames_seen
        for text in f.texts
        if text["type"] == "input_failed"
    )


def test_the_typed_text_is_never_sent_back(control_client, fake_tmux_scenario):
    frames_seen = []
    websocket, socket, frames = open_for_typing(control_client, frames_seen)
    socket.send_text(input_text(TYPED))
    assert wait_until(lambda: fake_tmux_scenario.typed() == [TYPED])
    fake_tmux_scenario.remove_session("api-dev")
    frames.until(lambda f: False)
    websocket.__exit__(None, None, None)

    assert TYPED not in json.dumps(frames.texts)
    assert TYPED.encode() not in frames.data
