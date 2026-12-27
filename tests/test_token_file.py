import os
import re
import stat
import subprocess
import threading
from pathlib import Path

from agentboard.terminals import TerminalAccess
from agentboard.token_file import (
    ROTATION_SECONDS,
    TOKEN_FILE_NAME,
    TokenFile,
    token_path_next_to,
)

ROOT = Path(__file__).parent.parent


class Clocks:
    def __init__(self):
        self.monotonic = 1000.0
        self.wall = 1_800_000_000.0

    def advance(self, seconds, wall=None):
        self.monotonic += seconds
        self.wall += seconds if wall is None else wall


def make(tmp_path):
    clocks = Clocks()
    access = TerminalAccess.enabled_for(8765)
    token_file = TokenFile(
        tmp_path / TOKEN_FILE_NAME,
        access,
        clock=lambda: clocks.monotonic,
        wall_clock=lambda: clocks.wall,
    )
    return token_file, access, clocks


def test_the_file_sits_next_to_the_config_file(tmp_path):
    assert (
        token_path_next_to(tmp_path / "agentboard.toml") == tmp_path.resolve() / "agentboard.token"
    )


def test_publishing_writes_only_the_token_and_only_the_owner_can_read_it(tmp_path):
    token_file, access, _ = make(tmp_path)

    token_file.publish()

    assert token_file.path.read_text() == access.token + "\n"
    assert re.fullmatch(r"[A-Za-z0-9_-]{43}\n", token_file.path.read_text())
    assert stat.S_IMODE(token_file.path.stat().st_mode) == 0o600


def test_an_old_file_with_open_permissions_is_closed_again(tmp_path):
    token_file, _, _ = make(tmp_path)
    token_file.path.write_text("velho")
    os.chmod(token_file.path, 0o644)

    token_file.publish()

    assert stat.S_IMODE(token_file.path.stat().st_mode) == 0o600
    assert "velho" not in token_file.path.read_text()


def test_the_token_is_not_changed_before_eight_hours(tmp_path):
    token_file, access, clocks = make(tmp_path)
    token_file.publish()
    first = access.token

    clocks.advance(ROTATION_SECONDS - 1)

    assert token_file.rotate_if_due() is False
    assert access.token == first
    assert token_file.path.read_text() == first + "\n"


def test_after_eight_hours_the_token_and_the_file_change_together(tmp_path):
    token_file, access, clocks = make(tmp_path)
    token_file.publish()
    first = access.token

    clocks.advance(ROTATION_SECONDS)

    assert token_file.rotate_if_due() is True
    assert access.token != first
    assert token_file.path.read_text() == access.token + "\n"
    assert access.accepts_token(access.token)
    assert not access.accepts_token(first)


def test_the_eight_hours_count_from_the_last_change(tmp_path):
    token_file, access, clocks = make(tmp_path)
    token_file.publish()
    clocks.advance(ROTATION_SECONDS)
    token_file.rotate_if_due()
    second = access.token

    clocks.advance(ROTATION_SECONDS - 1)

    assert token_file.rotate_if_due() is False
    assert access.token == second


def test_a_machine_that_sleeps_still_changes_the_token(tmp_path):
    token_file, _, clocks = make(tmp_path)
    token_file.publish()

    # o relógio de subida não andou, mas o da parede passou de 8 horas
    clocks.advance(0, wall=ROTATION_SECONDS + 5)

    assert token_file.is_due() is True


def test_a_wall_clock_set_back_does_not_postpone_the_change(tmp_path):
    token_file, _, clocks = make(tmp_path)
    token_file.publish()

    clocks.advance(ROTATION_SECONDS, wall=-3600)

    assert token_file.is_due() is True


def test_removing_deletes_the_file_and_is_safe_when_it_is_already_gone(tmp_path):
    token_file, _, _ = make(tmp_path)
    token_file.publish()

    token_file.remove()
    token_file.remove()

    assert not token_file.path.exists()


def test_the_keeper_stops_as_soon_as_it_is_told_to(tmp_path):
    token_file, _, _ = make(tmp_path)
    stop = threading.Event()
    keeper = threading.Thread(target=token_file.keep_fresh, args=(stop, 0.01), daemon=True)

    keeper.start()
    stop.set()
    keeper.join(timeout=2)

    assert not keeper.is_alive()


def test_the_keeper_changes_the_token_when_it_is_due(tmp_path):
    token_file, access, clocks = make(tmp_path)
    token_file.publish()
    first = access.token
    clocks.advance(ROTATION_SECONDS)
    stop = threading.Event()
    keeper = threading.Thread(target=token_file.keep_fresh, args=(stop, 0.01), daemon=True)

    keeper.start()
    for _ in range(200):
        if access.token != first:
            break
        stop.wait(0.01)
    stop.set()
    keeper.join(timeout=2)

    assert access.token != first
    assert token_file.path.read_text() == access.token + "\n"


def test_git_never_tracks_the_token_file(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text((ROOT / ".gitignore").read_text())
    (tmp_path / TOKEN_FILE_NAME).write_text("x\n")
    (tmp_path / "outro.token").write_text("x\n")

    ignored = subprocess.run(
        ["git", "-C", str(tmp_path), "check-ignore", TOKEN_FILE_NAME, "outro.token"],
        capture_output=True,
        text=True,
    )

    assert ignored.stdout.split() == [TOKEN_FILE_NAME, "outro.token"]
