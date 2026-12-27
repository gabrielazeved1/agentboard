import hashlib
import re

import pytest
from conftest import FakeClock

from agentboard.logins import (
    LOCK_SECONDS,
    LOGIN_SECONDS,
    MAX_LOGINS,
    MAX_WRONG,
    WRONG_WINDOW_SECONDS,
    Full,
    Locked,
    Logins,
    Opened,
    WrongToken,
)

TOKEN = "o-token-certo-do-servidor"


@pytest.fixture
def clocks():
    return FakeClock(start=500.0), FakeClock(start=1_800_000_000.0)


@pytest.fixture
def logins(clocks):
    monotonic, wall = clocks
    return Logins(clock=monotonic, wall_clock=wall)


def advance(clocks, monotonic=0, wall=0):
    clocks[0].advance(monotonic)
    clocks[1].advance(wall)


def open_one(logins):
    opened = logins.open(TOKEN, TOKEN)
    assert isinstance(opened, Opened)
    return opened.value


def test_the_limits_are_the_ones_of_the_contract():
    assert (LOGIN_SECONDS, MAX_LOGINS, MAX_WRONG, WRONG_WINDOW_SECONDS, LOCK_SECONDS) == (
        28_800,
        32,
        5,
        60,
        60,
    )


def test_the_right_token_opens_an_access_with_a_new_random_value(logins):
    first = logins.open(TOKEN, TOKEN)
    second = logins.open(TOKEN, TOKEN)

    assert isinstance(first, Opened)
    assert re.fullmatch(r"[A-Za-z0-9_-]{43}", first.value)
    assert first.expires_in == 28_800
    assert first.value != second.value


def test_spaces_and_line_breaks_around_the_token_are_ignored(logins):
    assert isinstance(logins.open(f"  {TOKEN}\n", TOKEN), Opened)


def test_a_wrong_token_opens_nothing(logins):
    assert isinstance(logins.open("outro", TOKEN), WrongToken)
    assert isinstance(logins.open("", TOKEN), WrongToken)
    assert isinstance(logins.open(TOKEN + "x", TOKEN), WrongToken)


def test_the_value_of_the_cookie_is_never_kept(logins):
    value = open_one(logins)
    login = logins.find(value)

    assert value not in repr(logins)
    assert value not in repr(vars(logins))
    assert value not in repr(login)
    assert value not in repr(vars(login))
    fingerprint = hashlib.sha256(value.encode()).hexdigest()
    assert fingerprint not in repr(logins)
    assert fingerprint not in repr(login)


def test_the_access_is_found_only_by_its_value(logins):
    value = open_one(logins)

    assert logins.find(value) is not None
    assert logins.find("inventado") is None
    assert logins.find(None) is None
    assert logins.find("") is None


def test_the_access_lasts_eight_hours_by_both_clocks(logins, clocks):
    value = open_one(logins)
    login = logins.find(value)

    advance(clocks, monotonic=28_799, wall=28_799)
    assert logins.find(value) is login
    assert logins.expires_in(login) == 1
    advance(clocks, monotonic=1, wall=1)
    assert logins.find(value) is None


@pytest.mark.parametrize(
    "monotonic, wall",
    [
        (28_800, 0),
        # a máquina dormiu: o relógio de subida para, o da parede não
        (2 * 3600, 8 * 3600),
        # o relógio da parede foi atrasado
        (8 * 3600, -3 * 3600),
        # o relógio da parede foi adiantado
        (5 * 3600, 8 * 3600),
    ],
)
def test_the_access_expires_when_either_clock_reaches_eight_hours(logins, clocks, monotonic, wall):
    value = open_one(logins)
    login = logins.find(value)

    advance(clocks, monotonic=monotonic, wall=wall)

    assert logins.has_expired(login)
    assert logins.find(value) is None
    # o vencido sai do registro: nem um relógio de volta o traz
    advance(clocks, monotonic=-monotonic, wall=-wall)
    assert logins.find(value) is None


def test_the_time_left_counts_the_clock_that_ran_the_most_and_never_goes_negative(logins, clocks):
    login = logins.find(open_one(logins))

    advance(clocks, monotonic=100.4, wall=3600.7)
    assert logins.expires_in(login) == 28_800 - 3601

    advance(clocks, wall=-7200)
    assert logins.expires_in(login) == 28_800 - 101

    advance(clocks, monotonic=40_000)
    assert logins.expires_in(login) == 0


def test_the_fifth_wrong_token_in_a_minute_locks_the_login_for_a_minute(logins, clocks):
    for _ in range(4):
        assert isinstance(logins.open("errado", TOKEN), WrongToken)
        advance(clocks, monotonic=10)

    locked = logins.open("errado", TOKEN)

    assert locked == Locked(retry_after=60)


def test_while_locked_even_the_right_token_is_refused(logins, clocks):
    for _ in range(5):
        logins.open("errado", TOKEN)

    advance(clocks, monotonic=20.5)
    assert logins.open(TOKEN, TOKEN) == Locked(retry_after=40)
    advance(clocks, monotonic=39)
    assert logins.open(TOKEN, TOKEN) == Locked(retry_after=1)
    advance(clocks, monotonic=0.5)

    assert isinstance(logins.open(TOKEN, TOKEN), Opened)


def test_attempts_during_the_lock_do_not_extend_it(logins, clocks):
    for _ in range(5):
        logins.open("errado", TOKEN)
    for _ in range(10):
        advance(clocks, monotonic=5)
        logins.open("errado", TOKEN)

    advance(clocks, monotonic=10)

    assert isinstance(logins.open(TOKEN, TOKEN), Opened)


def test_wrong_tokens_older_than_a_minute_do_not_count(logins, clocks):
    for _ in range(4):
        logins.open("errado", TOKEN)
    advance(clocks, monotonic=61)

    for _ in range(4):
        assert isinstance(logins.open("errado", TOKEN), WrongToken)
    assert isinstance(logins.open(TOKEN, TOKEN), Opened)


def test_the_lock_uses_the_clock_that_does_not_jump(logins, clocks):
    for _ in range(5):
        logins.open("errado", TOKEN)

    advance(clocks, wall=3600)

    assert isinstance(logins.open(TOKEN, TOKEN), Locked)


def test_no_more_than_thirty_two_accesses_are_open(logins):
    values = [open_one(logins) for _ in range(MAX_LOGINS)]

    assert isinstance(logins.open(TOKEN, TOKEN), Full)
    assert all(logins.find(value) is not None for value in values)


def test_the_limit_has_room_again_when_one_expires(logins, clocks):
    open_one(logins)
    advance(clocks, monotonic=10_000)
    for _ in range(MAX_LOGINS - 1):
        open_one(logins)
    advance(clocks, monotonic=18_800)

    assert isinstance(logins.open(TOKEN, TOKEN), Opened)


def test_the_limit_is_checked_after_the_token(logins):
    for _ in range(MAX_LOGINS):
        open_one(logins)

    assert isinstance(logins.open("errado", TOKEN), WrongToken)


def test_a_new_login_in_the_same_browser_replaces_the_old_one(logins):
    old = open_one(logins)
    login = logins.find(old)
    ending = object()
    logins.attach(login, ending)

    opened = logins.open(TOKEN, TOKEN, replacing=old)

    assert isinstance(opened, Opened)
    assert opened.ended == (ending,)
    assert logins.find(old) is None
    assert logins.find(opened.value) is not None


def test_replacing_an_unknown_value_ends_nothing(logins):
    kept = open_one(logins)

    opened = logins.open(TOKEN, TOKEN, replacing="inventado")

    assert opened.ended == ()
    assert logins.find(kept) is not None


def test_replacing_makes_room_in_a_full_registry(logins):
    values = [open_one(logins) for _ in range(MAX_LOGINS)]

    assert isinstance(logins.open(TOKEN, TOKEN, replacing=values[0]), Opened)


def test_a_wrong_token_never_ends_the_access_it_tried_to_replace(logins):
    value = open_one(logins)

    logins.open("errado", TOKEN, replacing=value)

    assert logins.find(value) is not None


def test_closing_ends_the_access_and_gives_back_its_connections(logins):
    value = open_one(logins)
    login = logins.find(value)
    first, second, gone = object(), object(), object()
    logins.attach(login, first)
    logins.attach(login, second)
    logins.attach(login, gone)
    logins.detach(login, gone)

    ended = logins.close(value)

    assert set(ended) == {first, second}
    assert logins.find(value) is None
    assert logins.close(value) == []


def test_closing_an_unknown_value_ends_nothing(logins):
    kept = open_one(logins)

    assert logins.close("inventado") == []
    assert logins.close(None) == []
    assert logins.find(kept) is not None


def test_detaching_twice_is_not_an_error(logins):
    login = logins.find(open_one(logins))
    connection = object()
    logins.attach(login, connection)

    logins.detach(login, connection)
    logins.detach(login, connection)


def test_closing_one_access_leaves_the_others(logins):
    first, second = open_one(logins), open_one(logins)

    logins.close(first)

    assert logins.find(second) is not None
