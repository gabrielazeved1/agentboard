import asyncio
import json
import logging
from pathlib import Path

import pytest
from conftest import FakeClock

from cidadolandia.keyboard import (
    MAX_PENDING_CHARS,
    KeyDelivery,
    PendingFull,
    parse_input_message,
    send_literal,
    split_in_pieces,
)
from cidadolandia.tmux import Tmux

SOURCE = Path(__file__).parent.parent / "src" / "cidadolandia"

LIMIT_CHARS = 20_100


def input_message(data):
    return json.dumps({"type": "input", "data": data})


@pytest.mark.parametrize(
    "data",
    ["ls\r", "\x1b[A", "\x03", "ação ñ é", "🙂", "a" * LIMIT_CHARS, "🙂" * LIMIT_CHARS],
)
def test_a_valid_input_message_gives_back_its_data(data):
    assert parse_input_message(input_message(data)) == data


@pytest.mark.parametrize(
    "text",
    [
        "isto não é json",
        "[]",
        '"input"',
        "42",
        "null",
        "{}",
        '{"type": "input"}',
        '{"data": "ls"}',
        '{"type": "input", "data": "ls", "extra": 1}',
        '{"type": "output", "data": "ls"}',
        '{"type": "open", "data": "ls"}',
        '{"type": "input", "data": 1}',
        '{"type": "input", "data": null}',
        '{"type": "input", "data": ["ls"]}',
        '{"type": "input", "data": ""}',
        '{"type": "input", "data": "a\\u0000b"}',
        '{"type": "input", "data": "\\ud800"}',
        '{"type": "input", "data": "\\udc00x"}',
    ],
)
def test_a_malformed_input_message_gives_none(text):
    assert parse_input_message(text) is None


def test_a_message_one_character_over_the_limit_gives_none():
    assert parse_input_message(input_message("a" * (LIMIT_CHARS + 1))) is None


def test_a_message_that_is_not_text_gives_none():
    assert parse_input_message(None) is None


# a mensagem pode ter até 128 mil bytes: json aninhado demais não pode derrubar a conexão
def test_a_deeply_nested_message_gives_none():
    assert parse_input_message("[" * 100_000) is None


# o limite é em bytes: o pedaço de caracteres de 3 bytes leva 2666 deles, não 2667
@pytest.mark.parametrize(
    ("character", "expected_pieces"), [("a", 3), ("ç", 5), ("€", 8), ("🙂", 10)]
)
def test_the_pieces_hold_at_most_the_limit_in_bytes_and_never_split_a_character(
    character, expected_pieces
):
    text = character * 20_000

    pieces = split_in_pieces(text)

    assert "".join(pieces) == text
    assert all(len(piece.encode()) <= 8000 for piece in pieces)
    assert len(pieces) == expected_pieces


def test_text_of_exactly_the_limit_is_one_piece():
    assert split_in_pieces("a" * 8000) == ["a" * 8000]


def test_text_one_byte_over_the_limit_is_two_pieces():
    pieces = split_in_pieces("a" * 8001)

    assert [len(piece) for piece in pieces] == [8000, 1]


def test_empty_text_has_no_pieces():
    assert split_in_pieces("") == []


def test_the_limit_can_be_given():
    assert split_in_pieces("abcdef", limit=4) == ["abcd", "ef"]
    assert split_in_pieces("aç🙂", limit=4) == ["aç", "🙂"]


# --- send_literal: um argumento só, sem shell, sem exceção ---


def send_keys_calls(scenario):
    return [call["argv"] for call in scenario.calls() if "send-keys" in call["argv"]]


def test_send_literal_calls_tmux_with_exactly_these_arguments(fake_tmux, fake_tmux_scenario):
    delivered = asyncio.run(send_literal(Tmux(str(fake_tmux)), "api-dev", "ls\r"))

    assert delivered is True
    assert send_keys_calls(fake_tmux_scenario) == [
        ["-u", "send-keys", "-c", "", "-t", "=api-dev:", "-l", "--", "ls\r"]
    ]
    assert fake_tmux_scenario.typed() == ["ls\r"]


AWKWARD_TEXTS = [
    "-n",
    "-l -- Enter",
    "Enter",
    "C-c",
    "kill-session",
    "$(touch /tmp/x)",
    "`id`",
    "aspas \" e ' juntas",
    "a;b && c | d > e",
    "linha 1\nlinha 2\r",
    "\x1b[A\x1b[B\x03",
    "ação ñ 🙂",
    "\\n \\x41",
]


@pytest.mark.parametrize("text", AWKWARD_TEXTS)
def test_the_text_is_always_one_single_argument_equal_to_the_original(
    fake_tmux, fake_tmux_scenario, text
):
    delivered = asyncio.run(send_literal(Tmux(str(fake_tmux)), "api-dev", text))

    assert delivered is True
    (argv,) = send_keys_calls(fake_tmux_scenario)
    assert argv[-1] == text
    assert argv[:-1] == ["-u", "send-keys", "-c", "", "-t", "=api-dev:", "-l", "--"]
    assert fake_tmux_scenario.typed() == [text]


def test_a_session_name_with_space_and_accent_is_one_argument(
    fake_tmux, fake_tmux_scenario, api_dir
):
    fake_tmux_scenario.add_session("ação 1", api_dir)

    delivered = asyncio.run(send_literal(Tmux(str(fake_tmux)), "ação 1", "oi"))

    assert delivered is True
    assert send_keys_calls(fake_tmux_scenario) == [
        ["-u", "send-keys", "-c", "", "-t", "=ação 1:", "-l", "--", "oi"]
    ]


def test_a_session_that_does_not_exist_is_false_without_an_exception(fake_tmux, fake_tmux_scenario):
    assert asyncio.run(send_literal(Tmux(str(fake_tmux)), "nao-existe", "oi")) is False
    assert fake_tmux_scenario.typed() == []


def test_an_exit_code_other_than_zero_is_false(fake_tmux, fake_tmux_scenario):
    fake_tmux_scenario.update(send_failure={"stderr": "falhou", "code": 1})

    assert asyncio.run(send_literal(Tmux(str(fake_tmux)), "api-dev", "oi")) is False
    assert fake_tmux_scenario.typed() == []


def test_a_tmux_that_takes_too_long_is_false_and_delivers_nothing(fake_tmux, fake_tmux_scenario):
    fake_tmux_scenario.update(send_delay=3)

    delivered = asyncio.run(send_literal(Tmux(str(fake_tmux), timeout=0.3), "api-dev", "oi"))

    assert delivered is False
    assert fake_tmux_scenario.typed() == []


def test_a_missing_tmux_is_false_without_an_exception(tmp_path):
    assert asyncio.run(send_literal(Tmux(str(tmp_path / "nao-existe")), "api-dev", "oi")) is False


# --- a fila de entrega: ordem, lotes, limite e conferência da sessão ---


class StubTmux:
    """um tmux que só anota o que recebeu e falha nas chamadas pedidas."""

    def __init__(self, fail_on_calls=()):
        self.fail_on_calls = set(fail_on_calls)
        self.texts = []
        self.calls = 0

    async def run(self, *arguments):
        self.calls += 1
        if self.calls in self.fail_on_calls:
            return 1, "", "stderr do falso"
        self.texts.append(arguments[-1])
        return 0, "", ""


# o asyncio também escreve no registro de depuração: só o que é do teclado importa aqui
def keyboard_log(caplog):
    return [r.getMessage() for r in caplog.records if r.name == "cidadolandia.keyboard"]


class Outcome:
    def __init__(self, still_listed=True):
        self.listed = still_listed
        self.checks = 0
        self.failures = 0
        self.failed = asyncio.Event()

    async def still_listed(self):
        self.checks += 1
        return self.listed

    async def on_failure(self):
        self.failures += 1
        self.failed.set()


async def wait_for(condition, seconds=3):
    async with asyncio.timeout(seconds):
        while not condition():
            await asyncio.sleep(0.01)


async def run_delivery(delivery, scenario):
    """roda a entrega até o cenário terminar e a cancela, como a conexão fazendo ao fechar."""
    task = asyncio.create_task(delivery.run())
    try:
        await scenario()
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


def make_delivery(tmux, outcome, clock=None, name="api-dev"):
    return KeyDelivery(
        tmux, name, outcome.still_listed, outcome.on_failure, clock=clock or FakeClock()
    )


def test_what_is_put_before_the_task_runs_goes_in_one_send_and_in_order():
    stub, outcome = StubTmux(), Outcome()
    delivery = make_delivery(stub, outcome)
    for text in ["a", "b", "\x1b[A"]:
        delivery.put(text)

    async def scenario():
        await wait_for(lambda: stub.texts)
        await asyncio.sleep(0.05)

    asyncio.run(run_delivery(delivery, scenario))

    assert stub.texts == ["ab\x1b[A"]
    assert outcome.failures == 0


@pytest.mark.parametrize("character", ["a", "ç", "€", "🙂"])
def test_a_long_text_goes_in_pieces_of_at_most_8000_bytes_and_in_order(character):
    stub, outcome = StubTmux(), Outcome()
    delivery = make_delivery(stub, outcome)
    text = character * 20_000
    delivery.put(text)

    async def scenario():
        await wait_for(lambda: "".join(stub.texts) == text)

    asyncio.run(run_delivery(delivery, scenario))

    assert len(stub.texts) > 1
    assert all(len(piece.encode()) <= 8000 for piece in stub.texts)
    assert outcome.failures == 0


def test_a_put_that_would_pass_the_limit_raises_and_keeps_nothing():
    delivery = make_delivery(StubTmux(), Outcome())
    delivery.put("a" * MAX_PENDING_CHARS)

    with pytest.raises(PendingFull):
        delivery.put("b")

    assert delivery.pending_chars == MAX_PENDING_CHARS


def test_what_is_being_delivered_still_counts_as_pending():
    class SlowTmux(StubTmux):
        async def run(self, *arguments):
            await asyncio.sleep(0.3)
            return await super().run(*arguments)

    stub, outcome = SlowTmux(), Outcome()
    delivery = make_delivery(stub, outcome)
    delivery.put("a" * 20_000)

    async def scenario():
        await wait_for(lambda: stub.calls == 0 and delivery.pending_chars > 0)
        await asyncio.sleep(0.05)
        assert delivery.pending_chars == 20_000
        for _ in range(9):
            delivery.put("a" * 20_000)
        with pytest.raises(PendingFull):
            delivery.put("a" * 20_000)

    asyncio.run(run_delivery(delivery, scenario))


def test_the_pending_count_goes_back_to_zero_after_the_delivery():
    stub, outcome = StubTmux(), Outcome()
    delivery = make_delivery(stub, outcome)
    delivery.put("oi")

    async def scenario():
        await wait_for(lambda: stub.texts)
        await wait_for(lambda: delivery.pending_chars == 0)

    asyncio.run(run_delivery(delivery, scenario))


def test_two_deliveries_inside_one_second_check_the_session_once_and_a_later_one_checks_again():
    stub, outcome, clock = StubTmux(), Outcome(), FakeClock()
    delivery = make_delivery(stub, outcome, clock)

    async def scenario():
        delivery.put("a")
        await wait_for(lambda: len(stub.texts) == 1)
        clock.advance(0.5)
        delivery.put("b")
        await wait_for(lambda: len(stub.texts) == 2)
        assert outcome.checks == 1
        clock.advance(1.0)
        delivery.put("c")
        await wait_for(lambda: len(stub.texts) == 3)
        assert outcome.checks == 2

    asyncio.run(run_delivery(delivery, scenario))


def test_a_session_that_is_no_longer_listed_gets_nothing_and_the_failure_is_told_once():
    stub, outcome = StubTmux(), Outcome(still_listed=False)
    delivery = make_delivery(stub, outcome)
    delivery.put("segredo")

    async def scenario():
        await outcome.failed.wait()
        await asyncio.sleep(0.05)

    asyncio.run(run_delivery(delivery, scenario))

    assert stub.texts == []
    assert outcome.failures == 1


def test_a_check_that_said_no_is_not_remembered():
    stub, outcome = StubTmux(), Outcome(still_listed=False)
    delivery = make_delivery(stub, outcome)

    async def scenario():
        delivery.put("a")
        await outcome.failed.wait()
        outcome.listed = True
        delivery.put("b")
        await wait_for(lambda: stub.texts == ["b"])

    asyncio.run(run_delivery(delivery, scenario))

    assert outcome.checks == 2
    assert outcome.failures == 1


def test_a_piece_that_fails_drops_the_rest_of_the_batch_and_the_next_batch_goes_through():
    stub, outcome = StubTmux(fail_on_calls={2}), Outcome()
    delivery = make_delivery(stub, outcome)
    first_batch = "a" * 20_000
    delivery.put(first_batch)

    async def scenario():
        await outcome.failed.wait()
        delivery.put("depois")
        await wait_for(lambda: stub.texts[-1:] == ["depois"])

    asyncio.run(run_delivery(delivery, scenario))

    assert outcome.failures == 1
    assert stub.calls == 3
    assert stub.texts == ["a" * 8000, "depois"]


def test_a_success_and_a_failure_log_nothing_of_the_text_or_of_the_tmux_error(
    fake_tmux, fake_tmux_scenario, caplog
):
    secret = "MARCADOR-DIGITADO-NAO-GRAVAR"
    outcome = Outcome()
    delivery = make_delivery(Tmux(str(fake_tmux)), outcome)

    async def scenario():
        delivery.put(secret)
        await wait_for(lambda: fake_tmux_scenario.typed())
        fake_tmux_scenario.update(send_failure={"stderr": "STDERR-SECRETO", "code": 1})
        delivery.put(secret + "2")
        await outcome.failed.wait()

    with caplog.at_level(logging.DEBUG):
        asyncio.run(run_delivery(delivery, scenario))

    assert secret not in caplog.text
    assert "STDERR-SECRETO" not in caplog.text
    assert keyboard_log(caplog) == ["tmux send-keys failed with exit code 1"]


def test_a_failure_by_timeout_logs_only_the_type_of_the_error(
    fake_tmux, fake_tmux_scenario, caplog
):
    fake_tmux_scenario.update(send_delay=3)

    with caplog.at_level(logging.DEBUG):
        asyncio.run(send_literal(Tmux(str(fake_tmux), timeout=0.3), "api-dev", "SEGREDO"))

    assert "SEGREDO" not in caplog.text
    assert keyboard_log(caplog) == ["tmux send-keys failed with TimeoutError"]


def test_only_keyboard_py_has_the_send_keys_verb():
    for path in SOURCE.rglob("*.py"):
        has_it = "send-keys" in path.read_text()
        assert has_it == (path.name == "keyboard.py"), path.name


def test_keyboard_py_never_uses_a_shell_or_a_tmux_verb_it_does_not_need():
    keyboard = (SOURCE / "keyboard.py").read_text()

    for forbidden in [
        "shell=True",
        "os.system",
        "subprocess.run",
        "subprocess.Popen",
        "kill-session",
        "load-buffer",
        "paste-buffer",
        "run-shell",
    ]:
        assert forbidden not in keyboard, forbidden


# o anyio (o TestClient do Starlette, por exemplo) cancela de novo a cada espera até a tarefa sair.
# um envio interrompido assim precisa esperar o processo que matou, senão o transporte dele fica
# solto e só é recolhido com o laço já fechado
def test_a_send_cancelled_again_and_again_still_waits_for_the_process_it_killed(
    fake_tmux, fake_tmux_scenario, monkeypatch
):
    fake_tmux_scenario.update(send_delay=3)
    started = []
    original = asyncio.create_subprocess_exec

    async def keep_the_process(*arguments, **options):
        process = await original(*arguments, **options)
        started.append(process)
        return process

    monkeypatch.setattr(asyncio, "create_subprocess_exec", keep_the_process)

    async def cancel_until_it_leaves():
        sending = asyncio.create_task(send_literal(Tmux(str(fake_tmux)), "api-dev", "oi"))
        await wait_for(lambda: started)
        await asyncio.sleep(0.2)
        while not sending.done():
            sending.cancel()
            await asyncio.sleep(0)
        # no instante em que o envio sai, o processo dele já terminou e foi esperado
        return sending, started[0].returncode

    sending, code_when_it_left = asyncio.run(cancel_until_it_leaves())

    assert sending.cancelled()
    assert code_when_it_left is not None
    assert fake_tmux_scenario.typed() == []
