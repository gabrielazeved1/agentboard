import asyncio
import logging

from agentboard.tmux import HISTORY_LINES, MAX_HISTORY_CHARS, Tmux

HISTORY = "/terminals/history?project=api&session=api-dev"
SECRET = "SEGREDO-DO-HISTORICO-123"


def test_the_history_of_a_listed_session_comes_as_plain_text(terminal_client, fake_tmux_scenario):
    fake_tmux_scenario.update(history={"api-dev": "primeira linha\nsegunda linha"})

    response = terminal_client.get(HISTORY)

    assert response.status_code == 200
    assert response.text == "primeira linha\nsegunda linha"
    assert response.headers["content-type"].startswith("text/plain")
    assert response.headers["cache-control"] == "no-store"


def test_the_history_needs_the_access(signed_out_client, fake_tmux_scenario):
    response = signed_out_client.get(HISTORY)

    assert response.status_code == 401
    assert response.json() == {"detail": "sem acesso"}
    assert fake_tmux_scenario.calls() == []


def test_the_history_is_refused_when_the_view_is_off(make_terminal_client, fake_tmux):
    from agentboard.terminals import TerminalAccess

    client = make_terminal_client(TerminalAccess.disabled(), Tmux(str(fake_tmux)))

    assert client.get(HISTORY).status_code == 403


def test_the_history_is_refused_from_another_origin(terminal_client):
    response = terminal_client.get(HISTORY, headers={"Origin": "http://127.0.0.1:9999"})

    assert response.status_code == 403


def test_the_history_of_an_unknown_project_or_session_is_not_found(
    terminal_client, fake_tmux_scenario
):
    assert (
        terminal_client.get("/terminals/history?project=nao-existe&session=api-dev").status_code
        == 404
    )
    assert terminal_client.get("/terminals/history?project=api&session=outra").status_code == 404
    assert terminal_client.get("/terminals/history?project=api").status_code == 404


def test_a_session_outside_the_project_never_has_its_history_read(
    terminal_client, fake_tmux_scenario, tmp_path
):
    fake_tmux_scenario.add_session("fora", str(tmp_path))

    response = terminal_client.get("/terminals/history?project=api&session=fora")

    assert response.status_code == 404
    assert not any("capture-pane" in call["argv"] for call in fake_tmux_scenario.calls())


def test_a_tmux_that_fails_answers_502_without_its_error_text(
    terminal_client, fake_tmux_scenario, caplog
):
    fake_tmux_scenario.update(history_failure={"stderr": SECRET, "code": 9})

    with caplog.at_level(logging.DEBUG):
        response = terminal_client.get(HISTORY)

    assert response.status_code == 502
    assert SECRET not in response.text
    assert SECRET not in caplog.text


def test_the_history_text_is_never_logged(terminal_client, fake_tmux_scenario, caplog):
    fake_tmux_scenario.update(history={"api-dev": SECRET})

    with caplog.at_level(logging.DEBUG):
        assert terminal_client.get(HISTORY).text == SECRET

    assert SECRET not in caplog.text


def test_reading_the_history_asks_tmux_for_the_session_by_exact_name(fake_tmux, fake_tmux_scenario):
    fake_tmux_scenario.update(history={"api-dev": "oi"})

    text = asyncio.run(Tmux(str(fake_tmux)).read_history("api-dev"))

    assert text == "oi"
    argv = next(c["argv"] for c in fake_tmux_scenario.calls() if "capture-pane" in c["argv"])
    assert argv == [
        "-u",
        "capture-pane",
        "-p",
        "-J",
        "-S",
        f"-{HISTORY_LINES}",
        "-t",
        "=api-dev:",
    ]


def test_a_very_long_history_keeps_only_the_end(fake_tmux, fake_tmux_scenario):
    fake_tmux_scenario.update(history={"api-dev": "a" * (MAX_HISTORY_CHARS + 50) + "FIM"})

    text = asyncio.run(Tmux(str(fake_tmux)).read_history("api-dev"))

    assert len(text) == MAX_HISTORY_CHARS
    assert text.endswith("FIM")
