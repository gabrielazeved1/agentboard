import asyncio
import os
import signal
import time

import pytest

from cidadolandia.viewer import open_viewer


def process_is_gone(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    return False


async def wait_until_gone(pid, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if process_is_gone(pid):
            return True
        await asyncio.sleep(0.05)
    return process_is_gone(pid)


async def wait_for_the_client(fake_tmux_scenario):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        clients = fake_tmux_scenario.attached()
        if clients and clients[0]["size"] is not None:
            return clients[0]
        await asyncio.sleep(0.05)
    raise AssertionError("o cliente falso não subiu")


@pytest.fixture
def the_clients_of_the_test(fake_tmux_scenario):
    yield
    # só encerra o que este teste abriu, pelo PID que o falso anotou
    for client in fake_tmux_scenario.attached():
        try:
            os.kill(client["pid"], signal.SIGKILL)
        except ProcessLookupError:
            pass


def keep_a_viewer_open_then_cancel(fake_tmux, fake_tmux_scenario, cancellations):
    fake_tmux_scenario.update(ignore_sigterm=True)

    async def scenario():
        async def keep_the_viewer_open():
            async with open_viewer(str(fake_tmux), "api-dev", 200, 50):
                await asyncio.sleep(60)

        task = asyncio.create_task(keep_the_viewer_open())
        client = await wait_for_the_client(fake_tmux_scenario)
        started = time.monotonic()
        for pause in cancellations:
            task.cancel()
            await asyncio.sleep(pause)
        with pytest.raises(asyncio.CancelledError):
            await task
        return client, await wait_until_gone(client["pid"], 4), time.monotonic() - started

    return asyncio.run(scenario())


def test_cancelling_the_task_ends_a_client_that_ignores_sigterm_within_three_seconds(
    fake_tmux, fake_tmux_scenario, the_clients_of_the_test
):
    client, gone, elapsed = keep_a_viewer_open_then_cancel(fake_tmux, fake_tmux_scenario, [0])

    assert gone
    assert elapsed < 3.5


def test_a_second_cancellation_during_the_wait_kills_the_client_at_once(
    fake_tmux, fake_tmux_scenario, the_clients_of_the_test
):
    # o servidor parando cancela de novo a tarefa que já está encerrando o cliente
    client, gone, elapsed = keep_a_viewer_open_then_cancel(fake_tmux, fake_tmux_scenario, [0.2, 0])

    assert gone
    assert elapsed < 1.5


def test_an_error_inside_the_block_also_ends_the_client(
    fake_tmux, fake_tmux_scenario, the_clients_of_the_test
):
    fake_tmux_scenario.update(ignore_sigterm=True)

    async def scenario():
        with pytest.raises(RuntimeError, match="falha no meio"):
            async with open_viewer(str(fake_tmux), "api-dev", 200, 50):
                await wait_for_the_client(fake_tmux_scenario)
                raise RuntimeError("falha no meio")

    started = time.monotonic()
    asyncio.run(scenario())

    (client,) = fake_tmux_scenario.attached()
    assert process_is_gone(client["pid"])
    assert time.monotonic() - started < 3.5
