import json
import logging
import os
import time
from pathlib import Path

from conftest import LOCAL_ORIGINS, TERMINAL_TOKEN
from fastapi.testclient import TestClient
from terminal_ws import Frames, time_limit  # noqa: F401  (time_limit é uma fixture automática)

from cidadolandia.api import create_app
from cidadolandia.keyboard import KeyDelivery
from cidadolandia.terminals import TerminalAccess
from cidadolandia.tmux import Tmux

MARCADOR = "MARCADOR-NAO-GRAVAR"
ORIGIN = "http://127.0.0.1:8765"
LOCAL_HEADERS = {"origin": ORIGIN, "host": "127.0.0.1"}
BEARER = {"authorization": f"Bearer {TERMINAL_TOKEN}"}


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
            "token": TERMINAL_TOKEN,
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


def go_through_the_whole_flow(client, fake_tmux_scenario, api_dir):
    """percorre o fluxo inteiro e devolve tudo o que voltou por HTTP, como texto"""
    answers = []

    def keep(response):
        answers.append(response.text)
        answers.append(str(response.headers))

    keep(client.get("/terminals/status"))
    keep(client.get("/terminals/sessions?project=api", headers=BEARER))
    keep(client.get("/terminals/sessions?project=site", headers=BEARER))
    # recusas de cada tipo
    keep(client.get("/terminals/sessions?project=api"))
    keep(
        client.get("/terminals/sessions?project=api", headers={**BEARER, "origin": "https://x.com"})
    )
    keep(client.get("/terminals/sessions?project=api", headers={**BEARER, "host": "evil.com"}))
    keep(client.get("/terminals/sessions?project=nao-existe", headers=BEARER))
    keep(client.get("/terminals/sessions?project=api", headers={"authorization": "Bearer errado"}))

    with client.websocket_connect("/terminals/ws", headers=LOCAL_HEADERS) as websocket:
        websocket.send_text(open_message())
        read_until_the_marker(websocket)
        websocket.send_text("o que o usuário digitou")
    for refused in (
        open_message(token="token-errado"),
        open_message(session="nao-existe"),
        open_message(project="nao-existe"),
        "isto não é json",
    ):
        with client.websocket_connect("/terminals/ws", headers=LOCAL_HEADERS) as websocket:
            websocket.send_text(refused)
            websocket.receive()
    # um erro forçado no tmux cujo texto de erro traz o marcador, o token e a pasta
    fake_tmux_scenario.update(
        list_failure={
            "stderr": f"{MARCADOR} {TERMINAL_TOKEN} {api_dir}",
            "code": 9,
        }
    )
    keep(client.get("/terminals/sessions?project=api", headers=BEARER))
    return answers


def test_terminal_content_and_the_token_never_reach_disk_logs_screen_or_answers(
    config, tracker, fake_tmux, fake_tmux_scenario, api_dir, tmp_path, caplog, capsys, monkeypatch
):
    fake_tmux_scenario.update(attach_output=[f"{MARCADOR}\r\n", "tamanho {columns}x{rows}\r\n"])
    scenario_file = fake_tmux_scenario.path
    access = TerminalAccess(enabled=True, token=TERMINAL_TOKEN, allowed_origins=frozenset({ORIGIN}))
    # a linha do token entregue à tela é a única exceção: o teste a injeta e a lê
    shown_on_screen = []
    app = create_app(
        config, tracker, write=shown_on_screen.append, access=access, tmux=Tmux(str(fake_tmux))
    )
    cwd = Path.cwd()
    before = files_under(tmp_path, cwd / "src", cwd / "tests")
    before_in_cwd = {path.name for path in cwd.iterdir()}
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "casa")

    with caplog.at_level(logging.DEBUG):
        with TestClient(app, base_url="http://127.0.0.1") as client:
            answers = go_through_the_whole_flow(client, fake_tmux_scenario, api_dir)

    printed = capsys.readouterr()
    after = files_under(tmp_path, cwd / "src", cwd / "tests")
    changed_files = {
        path: content
        for path, content in after.items()
        if path != scenario_file and before.get(path) != content
    }
    secrets = [MARCADOR, TERMINAL_TOKEN]
    everywhere = {
        "respostas HTTP": "\n".join(answers),
        "log": caplog.text,
        "stdout": printed.out,
        "stderr": printed.err,
        "repr do acesso": repr(access) + str(access),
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

    from cidadolandia.display import render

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
        response = client.get("/terminals/sessions?project=api", headers=BEARER)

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
        client.get("/terminals/sessions?project=api", headers=BEARER)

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
    websocket = client.websocket_connect("/terminals/ws", headers=LOCAL_HEADERS)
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
            type_through_every_failure(client, fake_tmux_scenario, frames_seen)
            answers = [client.get("/terminals/status").text, client.get("/state").text]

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
        for secret in (TYPED, FAKE_PASSWORD, TERMINAL_TOKEN):
            assert secret not in text, f"{secret} em {place}"
    for path, content in changed_files.items():
        for secret in (TYPED, FAKE_PASSWORD, TERMINAL_TOKEN):
            assert secret.encode() not in content, f"{secret} em {path}"
    assert {path.name for path in cwd.iterdir()} == before_in_cwd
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
