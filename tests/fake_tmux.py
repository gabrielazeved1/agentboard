#!/usr/bin/env python3
"""tmux falso para os testes: nunca toca num tmux de verdade.

o cenário vem do arquivo json apontado por FAKE_TMUX_SCENARIO e cada chamada
é anotada, uma linha json, no arquivo de FAKE_TMUX_LOG.
"""

import json
import os
import select
import signal
import sys
import time
import tty

UNEXPECTED = "fake tmux: argumento inesperado"
LIST_FORMAT = "#{session_name}\t#{window_width}\t#{window_height}\t#{pane_current_path}"


def read_scenario():
    with open(os.environ["FAKE_TMUX_SCENARIO"]) as scenario_file:
        return json.load(scenario_file)


def write_log(entry):
    with open(os.environ["FAKE_TMUX_LOG"], "a") as log_file:
        log_file.write(json.dumps(entry) + "\n")


def fail(message, code):
    print(message, file=sys.stderr)
    return code


# falha só as próximas N consultas e depois volta ao normal, para o teste não depender de tempo
def consume_one_list_failure(scenario):
    scenario["list_failures_left"] -= 1
    with open(os.environ["FAKE_TMUX_SCENARIO"], "w") as scenario_file:
        json.dump(scenario, scenario_file)


def list_sessions(scenario, arguments):
    if arguments != ["-F", LIST_FORMAT]:
        return fail(UNEXPECTED, 2)
    delay = scenario.get("list_delay", 0)
    if delay:
        time.sleep(delay)
    failure = scenario.get("list_failure")
    if failure:
        return fail(failure["stderr"], failure["code"])
    if scenario.get("list_failures_left", 0) > 0:
        consume_one_list_failure(scenario)
        return fail("falha passageira do falso", 3)
    if not scenario.get("server", True) or not scenario["sessions"]:
        return fail("no server running on /tmp/fake", 1)
    for session in scenario["sessions"]:
        print(
            LIST_FORMAT.replace("#{session_name}", session["name"])
            .replace("#{window_width}", str(session["columns"]))
            .replace("#{window_height}", str(session["rows"]))
            .replace("#{pane_current_path}", session["path"])
        )
    return 0


def show_status_option(scenario, arguments):
    well_formed = (
        len(arguments) == 5
        and arguments[:3] == ["-v", "-A", "-t"]
        and arguments[3].startswith("=")
        and arguments[3].endswith(":")
        and arguments[4] == "status"
    )
    if not well_formed:
        return fail(UNEXPECTED, 2)
    name = arguments[3][1:-1]
    for session in scenario["sessions"]:
        if session["name"] == name:
            print(session.get("status", "on"))
            return 0
    return fail("can't find session", 1)


ATTACH_ARGUMENTS = ["-u", "-T", "256,RGB", "attach-session", "-r", "-f", "ignore-size", "-t"]
POLL_SECONDS = 0.05
READ_COMMANDS = (["list-sessions"], ["show-options"], ["send-keys"], ["capture-pane"])


def session_exists(name):
    return any(session["name"] == name for session in read_scenario()["sessions"])


# imita o cliente do tmux: pinta a saída do cenário no tamanho do terminal que recebeu e fica
# anotando o que chega no stdin, para o teste provar que nada chega
# só a forma que o servidor usa: ["-c", "", "-t", "=nome:", "-l", "--", texto]. qualquer outra sai
# com 2. o tmux de verdade recusa o send-keys sem `-c ""` quando há um cliente `attach -r` ligado
def send_keys(scenario, arguments):
    well_formed = (
        len(arguments) == 7
        and arguments[:3] == ["-c", "", "-t"]
        and arguments[3].startswith("=")
        and arguments[3].endswith(":")
        and arguments[4:6] == ["-l", "--"]
    )
    if not well_formed:
        return fail(UNEXPECTED, 2)
    arguments = arguments[2:]
    if not session_exists(arguments[1][1:-1]):
        return fail("can't find session: " + arguments[1][1:-1], 1)
    delay = scenario.get("send_delay", 0)
    if delay:
        time.sleep(delay)
    failure = scenario.get("send_failure")
    if failure:
        return fail(failure["stderr"], failure["code"])
    entry = {"event": "keys", "pid": os.getpid(), "hex": arguments[4].encode().hex()}
    write_log({**entry, "session": arguments[1][1:-1]})
    return 0


# só a forma que o servidor usa: ["-p", "-J", "-S", "-3000", "-t", "=nome:"]. o texto vem do cenário
def capture_pane(scenario, arguments):
    well_formed = (
        len(arguments) == 6
        and arguments[:3] == ["-p", "-J", "-S"]
        and arguments[3].startswith("-")
        and arguments[3][1:].isdigit()
        and arguments[4] == "-t"
        and arguments[5].startswith("=")
        and arguments[5].endswith(":")
    )
    if not well_formed:
        return fail(UNEXPECTED, 2)
    name = arguments[5][1:-1]
    if not session_exists(name):
        return fail("can't find pane: " + name, 1)
    failure = scenario.get("history_failure")
    if failure:
        return fail(failure["stderr"], failure["code"])
    print(scenario.get("history", {}).get(name, ""))
    return 0


def attach_session(scenario, argv):
    well_formed = (
        len(argv) == len(ATTACH_ARGUMENTS) + 1
        and argv[:-1] == ATTACH_ARGUMENTS
        and argv[-1].startswith("=")
    )
    if not well_formed:
        return fail(UNEXPECTED, 2)
    name = argv[-1][1:]
    if not session_exists(name):
        return fail("can't find session: " + name, 1)
    if not os.isatty(0):
        return fail("open terminal failed: not a terminal", 3)
    columns, rows = os.get_terminal_size(0)
    write_log({"event": "size", "pid": os.getpid(), "columns": columns, "rows": rows})
    ignored = signal.SIG_IGN if scenario.get("ignore_sigterm") else None
    for number in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(number, ignored or stop_after_logging_termination)
    tty.setraw(0)
    for text in scenario.get("attach_output", []):
        shown = text.format(columns=columns, rows=rows, marker=scenario.get("marker", ""))
        os.write(1, shown.encode())
    return wait_for_the_session_to_end(
        name,
        stubborn=bool(scenario.get("ignore_sigterm")),
        exit_output=scenario.get("exit_output", []),
    )


def stop_after_logging_termination(number, frame):
    write_log({"event": "terminated", "pid": os.getpid()})
    os._exit(0)


# um cliente teimoso não sai nem quando o terminal some: só o kill o derruba
def wait_for_the_session_to_end(name, stubborn=False, exit_output=()):
    while True:
        try:
            ready, _, _ = select.select([0], [], [], POLL_SECONDS)
            received = os.read(0, 4096) if ready else b""
        except OSError:
            if stubborn:
                time.sleep(POLL_SECONDS)
                continue
            return 0
        if ready and not received:
            if stubborn:
                time.sleep(POLL_SECONDS)
                continue
            return 0
        if received:
            write_log({"event": "stdin", "pid": os.getpid(), "hex": received.hex()})
        if not session_exists(name):
            # o tmux de verdade limpa a tela, sai da tela alternativa e escreve "[exited]"
            for text in exit_output:
                os.write(1, text.encode())
            write_log({"event": "ended", "pid": os.getpid()})
            return 0


def main(argv):
    scenario = read_scenario()
    write_log(
        {
            "argv": argv,
            "pid": os.getpid(),
            "has_tmux_env": "TMUX" in os.environ,
            "term": os.environ.get("TERM"),
        }
    )
    if "attach-session" in argv:
        return attach_session(scenario, argv)
    # os comandos de leitura levam -u, como o servidor os chama
    if argv[:1] == ["-u"] and argv[1:2] in READ_COMMANDS:
        argv = argv[1:]
    elif argv[:1] in READ_COMMANDS:
        return fail(UNEXPECTED + " (faltou -u)", 2)
    if argv == ["-V"]:
        print(scenario.get("version", "tmux 3.4"))
        return 0
    if argv[:1] == ["list-sessions"]:
        return list_sessions(scenario, argv[1:])
    if argv[:1] == ["show-options"]:
        return show_status_option(scenario, argv[1:])
    if argv[:1] == ["send-keys"]:
        return send_keys(scenario, argv[1:])
    if argv[:1] == ["capture-pane"]:
        return capture_pane(scenario, argv[1:])
    return fail(UNEXPECTED, 2)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
