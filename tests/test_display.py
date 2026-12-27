import asyncio
import contextlib
import logging
import threading
import time
from datetime import datetime

import pytest

from cidadolandia.display import COLORS, render, run_display
from cidadolandia.tracker import ProjectState

AGORA = datetime(2026, 12, 25, 14, 32, 5)

ROTULOS = {
    ProjectState.WORKING: "trabalhando",
    ProjectState.WAITING: "esperando você",
    ProjectState.STOPPED: "parado",
    ProjectState.NO_SIGNAL: "sem sinal",
}


def test_render_shows_every_project_with_name_and_portuguese_label_in_one_text():
    states = {
        "api": ProjectState.WORKING,
        "site": ProjectState.WAITING,
        "docs": ProjectState.STOPPED,
    }

    text = render(states, AGORA)

    for name, state in states.items():
        linha = next(linha for linha in text.splitlines() if name in linha)
        assert ROTULOS[state] in linha
    assert "14:32:05" in text


def test_render_keeps_the_order_it_received():
    text = render({"zeta": ProjectState.STOPPED, "alfa": ProjectState.STOPPED}, AGORA)

    assert text.index("zeta") < text.index("alfa")


@pytest.mark.parametrize("state", list(ProjectState))
def test_render_has_a_label_for_every_state(state):
    assert ROTULOS[state] in render({"api": state}, AGORA)


async def run_for(seconds, coroutine):
    task = asyncio.create_task(coroutine)
    await asyncio.sleep(seconds)
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task


def test_run_display_survives_an_error_and_draws_on_the_next_iteration(caplog):
    calls = []
    written = []

    def get_states():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("MARCADOR-NAO-GRAVAR")
        return {"api": ProjectState.WORKING}

    with caplog.at_level(logging.ERROR):
        asyncio.run(run_for(0.2, run_display(get_states, written.append, interval=0.01)))

    assert len(calls) > 1
    assert any("api" in text for text in written)
    assert "RuntimeError" in caplog.text
    assert "MARCADOR-NAO-GRAVAR" not in caplog.text


def test_run_display_draws_a_new_state_on_the_next_iteration():
    states = {"api": ProjectState.STOPPED}
    written = []

    async def scenario():
        task = asyncio.create_task(run_display(lambda: dict(states), written.append, 0.01))
        await asyncio.sleep(0.05)
        states["api"] = ProjectState.WAITING
        await asyncio.sleep(0.1)
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task

    asyncio.run(scenario())

    assert "parado" in written[0]
    assert "esperando você" in written[-1]


def test_a_blocked_write_does_not_block_the_event_loop():
    release = threading.Event()

    def blocked_write(text):
        release.wait(timeout=3)

    async def scenario():
        task = asyncio.create_task(
            run_display(lambda: {"api": ProjectState.STOPPED}, blocked_write, interval=0.01)
        )
        started = time.monotonic()
        for _ in range(5):
            await asyncio.sleep(0.01)
        elapsed = time.monotonic() - started
        release.set()
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
        return elapsed

    assert asyncio.run(scenario()) < 1.0


def test_render_shows_no_signal_with_its_own_color():
    colors = {state: COLORS[state] for state in ProjectState}

    text = render({"api": ProjectState.NO_SIGNAL}, AGORA)

    assert len(set(colors.values())) == len(ProjectState)
    assert f"{colors[ProjectState.NO_SIGNAL]}sem sinal" in text


NOTICE = "Terminais ao vivo ligados. Abra: http://127.0.0.1:8765/#token=abc"


def test_render_without_a_notice_is_exactly_what_it_always_was():
    text = render({"api": ProjectState.WORKING}, AGORA)

    assert text == "Cidadolândia - 14:32:05\n\napi  \x1b[36mtrabalhando\x1b[0m\n"
    assert render({"api": ProjectState.WORKING}, AGORA, None) == text
    assert render({"api": ProjectState.WORKING}, AGORA, notice=None) == text


def test_render_puts_the_notice_once_after_the_projects_with_a_blank_line_before():
    states = {"api": ProjectState.WORKING, "site": ProjectState.STOPPED}

    text = render(states, AGORA, notice=NOTICE)

    assert text.count(NOTICE) == 1
    assert text == render(states, AGORA) + "\n" + NOTICE + "\n"
    assert text.index("site") < text.index(NOTICE)


def test_run_display_repeats_the_notice_in_every_redraw():
    written = []

    asyncio.run(
        run_for(
            0.15,
            run_display(
                lambda: {"api": ProjectState.WORKING}, written.append, interval=0.01, notice=NOTICE
            ),
        )
    )

    assert len(written) > 2
    assert all(NOTICE in text for text in written)
