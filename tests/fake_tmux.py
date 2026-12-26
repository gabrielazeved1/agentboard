#!/usr/bin/env python3
"""tmux falso para os testes: nunca toca num tmux de verdade.

o cenário vem do arquivo json apontado por FAKE_TMUX_SCENARIO e cada chamada
é anotada, uma linha json, no arquivo de FAKE_TMUX_LOG.
"""

import json
import os
import sys
import time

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


def list_sessions(scenario, arguments):
    if arguments != ["-F", LIST_FORMAT]:
        return fail(UNEXPECTED, 2)
    delay = scenario.get("list_delay", 0)
    if delay:
        time.sleep(delay)
    failure = scenario.get("list_failure")
    if failure:
        return fail(failure["stderr"], failure["code"])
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
        and arguments[4] == "status"
    )
    if not well_formed:
        return fail(UNEXPECTED, 2)
    name = arguments[3][1:]
    for session in scenario["sessions"]:
        if session["name"] == name:
            print(session.get("status", "on"))
            return 0
    return fail("can't find session", 1)


def main(argv):
    scenario = read_scenario()
    write_log({"argv": argv, "has_tmux_env": "TMUX" in os.environ, "term": os.environ.get("TERM")})
    if argv == ["-V"]:
        print(scenario.get("version", "tmux 3.4"))
        return 0
    if argv[:1] == ["list-sessions"]:
        return list_sessions(scenario, argv[1:])
    if argv[:1] == ["show-options"]:
        return show_status_option(scenario, argv[1:])
    return fail(UNEXPECTED, 2)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
