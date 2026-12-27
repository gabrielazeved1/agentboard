import ast
import asyncio
import logging
import os
import time
from pathlib import Path

import anyio
import pytest

from agentboard.tmux import Tmux, parse_sessions, version_is_supported, wait_for_the_end

SOURCE_FOLDER = Path(__file__).parent.parent / "src" / "agentboard"
TAB = "\t"


def run(coroutine):
    return asyncio.run(coroutine)


def test_parse_sessions_reads_name_size_and_folder(tmp_path):
    sessions = parse_sessions(f"api-dev{TAB}200{TAB}50{TAB}{tmp_path}\n")

    assert [(s.name, s.columns, s.rows, s.path) for s in sessions] == [
        ("api-dev", 200, 50, tmp_path.resolve())
    ]


def test_parse_sessions_keeps_a_folder_that_has_a_tab(tmp_path):
    sessions = parse_sessions(f"a{TAB}80{TAB}24{TAB}{tmp_path}/com{TAB}tab\n")

    assert len(sessions) == 1
    assert sessions[0].path.name == f"com{TAB}tab"


@pytest.mark.parametrize(
    "line",
    [
        "",
        "so-um-campo",
        f"a{TAB}80{TAB}24",
        f"{TAB}80{TAB}24{TAB}/tmp",
        f"a{TAB}0{TAB}24{TAB}/tmp",
        f"a{TAB}80{TAB}0{TAB}/tmp",
        f"a{TAB}501{TAB}24{TAB}/tmp",
        f"a{TAB}80{TAB}501{TAB}/tmp",
        f"a{TAB}-1{TAB}24{TAB}/tmp",
        f"a{TAB}larga{TAB}24{TAB}/tmp",
        f"a{TAB}80{TAB}alta{TAB}/tmp",
        f"a{TAB}80{TAB}24{TAB}",
        f"a{TAB}80{TAB}24{TAB}relativo/pasta",
    ],
)
def test_parse_sessions_drops_a_line_that_is_not_well_formed(line):
    assert parse_sessions(line + "\n") == []


def test_parse_sessions_keeps_the_good_lines_around_a_bad_one(tmp_path):
    text = f"a{TAB}80{TAB}24{TAB}{tmp_path}\nlixo\nb{TAB}81{TAB}25{TAB}{tmp_path}\n"

    assert [s.name for s in parse_sessions(text)] == ["a", "b"]


@pytest.mark.parametrize(
    ("text", "supported"),
    [
        ("tmux 3.4", True),
        ("tmux 3.3a", True),
        ("tmux next-3.5", True),
        ("tmux 3.2", True),
        ("tmux 3.1c", False),
        ("tmux 2.9", False),
        ("tmux master", True),
        ("lixo", False),
        ("", False),
    ],
)
def test_version_support_starts_at_3_2(text, supported):
    assert version_is_supported(text) is supported


def test_status_is_ok_for_a_new_tmux(fake_tmux):
    assert run(Tmux(str(fake_tmux)).status()) == "ok"


def test_status_is_old_below_3_2(fake_tmux, fake_tmux_scenario):
    fake_tmux_scenario.update(version="tmux 3.1c")

    assert run(Tmux(str(fake_tmux)).status()) == "old"


def test_status_is_missing_without_the_executable(tmp_path):
    assert run(Tmux(str(tmp_path / "nao-existe")).status()) == "missing"
    assert run(Tmux(None).status()) == "missing"


def test_the_version_is_cached_for_30_seconds(fake_tmux, fake_tmux_scenario, clock):
    tmux = Tmux(str(fake_tmux), clock=clock)

    run(tmux.status())
    clock.advance(29)
    run(tmux.status())
    assert [c["argv"] for c in fake_tmux_scenario.calls()] == [["-V"]]

    clock.advance(2)
    run(tmux.status())
    assert [c["argv"] for c in fake_tmux_scenario.calls()] == [["-V"], ["-V"]]


def test_list_sessions_asks_for_the_exact_format(fake_tmux, fake_tmux_scenario):
    listing = run(Tmux(str(fake_tmux)).list_sessions())

    assert listing.state == "ok"
    assert [s.name for s in listing.sessions] == ["api-dev", "api-testes", "site-dev"]
    assert [c["argv"] for c in fake_tmux_scenario.calls()] == [
        ["-V"],
        [
            "-u",
            "list-sessions",
            "-F",
            f"#{{session_name}}{TAB}#{{window_width}}{TAB}#{{window_height}}{TAB}#{{pane_current_path}}",
        ],
    ]


def test_list_sessions_without_a_server_is_no_server(fake_tmux, fake_tmux_scenario):
    fake_tmux_scenario.update(server=False)

    listing = run(Tmux(str(fake_tmux)).list_sessions())

    assert (listing.state, listing.sessions) == ("no_server", [])


def test_list_sessions_with_a_connection_error_is_no_server(fake_tmux, fake_tmux_scenario):
    fake_tmux_scenario.update(list_failure={"code": 1, "stderr": "error connecting to /x"})

    assert run(Tmux(str(fake_tmux)).list_sessions()).state == "no_server"


def test_list_sessions_with_an_old_tmux_does_not_list(fake_tmux, fake_tmux_scenario):
    fake_tmux_scenario.update(version="tmux 3.1")

    listing = run(Tmux(str(fake_tmux)).list_sessions())

    assert (listing.state, listing.sessions) == ("old", [])
    assert [c["argv"] for c in fake_tmux_scenario.calls()] == [["-V"]]


def test_list_sessions_without_the_executable_is_missing(tmp_path):
    listing = run(Tmux(str(tmp_path / "nao-existe")).list_sessions())

    assert (listing.state, listing.sessions) == ("missing", [])


def test_list_sessions_that_takes_too_long_is_no_server(fake_tmux, fake_tmux_scenario):
    fake_tmux_scenario.update(list_delay=5)
    tmux = Tmux(str(fake_tmux))
    run(tmux.status())
    tmux.timeout = 0.3

    listing = run(tmux.list_sessions())

    assert (listing.state, listing.sessions) == ("no_server", [])


def test_list_sessions_logs_only_the_kind_of_a_bad_exit(fake_tmux, fake_tmux_scenario, caplog):
    fake_tmux_scenario.update(list_failure={"code": 3, "stderr": "SEGREDO-DO-TMUX"})

    with caplog.at_level(logging.DEBUG):
        listing = run(Tmux(str(fake_tmux)).list_sessions())

    assert listing.state == "no_server"
    own_records = [r for r in caplog.records if r.name == "agentboard.tmux"]
    assert [r.levelno for r in own_records] == [logging.ERROR]
    assert "SEGREDO-DO-TMUX" not in caplog.text


def test_tmux_runs_without_the_tmux_variable_and_with_a_terminal(
    fake_tmux, fake_tmux_scenario, monkeypatch
):
    monkeypatch.setenv("TMUX", "/x")

    run(Tmux(str(fake_tmux)).status())

    call = fake_tmux_scenario.calls()[0]
    assert call["has_tmux_env"] is False
    assert call["term"] == "xterm-256color"


@pytest.mark.parametrize(
    ("status", "lines"),
    [("off", 0), ("on", 1), ("2", 2), ("3", 3), ("5", 5), ("6", 1), ("0", 1), ("talvez", 1)],
)
def test_status_lines_reads_the_status_option(fake_tmux, fake_tmux_scenario, status, lines):
    scenario = {
        "name": "api-dev",
        "path": "/x",
        "columns": 80,
        "rows": 24,
        "status": status,
    }
    fake_tmux_scenario.update(sessions=[scenario])

    assert run(Tmux(str(fake_tmux)).status_lines("api-dev")) == lines


def test_status_lines_asks_for_the_exact_session(fake_tmux, fake_tmux_scenario):
    run(Tmux(str(fake_tmux)).status_lines("ação 1"))

    assert fake_tmux_scenario.calls()[-1]["argv"] == [
        "-u",
        "show-options",
        "-v",
        "-A",
        "-t",
        "=ação 1:",
        "status",
    ]


def test_status_lines_of_a_session_that_is_gone_falls_back_to_one(fake_tmux):
    assert run(Tmux(str(fake_tmux)).status_lines("nao-existe")) == 1


def test_the_code_never_uses_a_shell_and_only_these_tmux_verbs():
    forbidden_verbs = {
        "send-keys",
        "kill-session",
        "kill-server",
        "new-session",
        "resize-window",
        "resize-pane",
        "select-window",
        "select-pane",
        "detach-client",
        "run-shell",
        "pipe-pane",
    }
    used = set()
    for name in ["tmux.py", "viewer.py"]:
        source = (SOURCE_FOLDER / name).read_text()
        strings = {
            node.value for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Constant)
        }
        for forbidden in (
            "shell=True",
            "os.system",
            "os.popen",
            "subprocess.run",
            "subprocess.Popen",
        ):
            assert forbidden not in source, f"{forbidden} em {name}"
        assert not forbidden_verbs & strings, name
        used |= strings
    assert {"-V", "list-sessions", "show-options", "attach-session"} <= used


def test_cancelling_a_call_does_not_leave_the_tmux_process_behind(fake_tmux, fake_tmux_scenario):
    fake_tmux_scenario.update(list_delay=5)
    tmux = Tmux(str(fake_tmux), timeout=10)

    async def scenario():
        await tmux.status()  # aquece a versão: só a consulta de sessões fica lenta
        task = asyncio.create_task(tmux.list_sessions())
        deadline = asyncio.get_running_loop().time() + 5
        while not any("list-sessions" in call["argv"] for call in fake_tmux_scenario.calls()):
            assert asyncio.get_running_loop().time() < deadline, "o falso não foi chamado"
            await asyncio.sleep(0.05)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        (call,) = [c for c in fake_tmux_scenario.calls() if "list-sessions" in c["argv"]]
        return call["pid"]

    pid = run(scenario())

    deadline = time.monotonic() + 2
    while time.monotonic() < deadline and process_exists(pid):
        time.sleep(0.05)
    assert not process_exists(pid)


def process_exists(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


# o anyio só engole o cancelamento que traz a mensagem dele. um CancelledError novo, criado depois
# de esperar o processo morto, escapava do escopo e virava erro da conexão
def test_a_cancel_scope_that_interrupts_the_wait_for_a_killed_process_still_catches_its_cancel():
    class SlowToDie:
        returncode = None

        async def wait(self):
            await asyncio.sleep(0.2)
            self.returncode = -9
            return -9

    async def stop_after_a_timeout():
        process = SlowToDie()
        with anyio.CancelScope() as scope:
            asyncio.get_running_loop().call_later(0.05, scope.cancel)
            try:
                raise TimeoutError
            except TimeoutError:
                await wait_for_the_end(process)
                raise
        return scope.cancelled_caught, process.returncode

    assert anyio.run(stop_after_a_timeout) == (True, -9)
