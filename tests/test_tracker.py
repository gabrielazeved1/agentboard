from dataclasses import fields

import pytest
from conftest import load_event

from cidadolandia.tracker import ProjectState, Session, SessionState, Tracker


@pytest.fixture
def tracker(clock):
    return Tracker(["api", "site"], silence_seconds=300, clock=clock)


def send(tracker, fixture_name, session_id="s1", project="api"):
    event = load_event(fixture_name)
    tracker.apply(project, session_id, event["hook_event_name"], event.get("notification_type"))


def test_project_without_sessions_is_stopped_and_keeps_configured_order(tracker):
    states = tracker.project_states()

    assert list(states) == ["api", "site"]
    assert states == {"api": ProjectState.STOPPED, "site": ProjectState.STOPPED}


def test_session_start_creates_a_stopped_session(tracker):
    send(tracker, "session_start")

    assert tracker.sessions["s1"].state == SessionState.STOPPED
    assert tracker.project_states()["api"] == ProjectState.STOPPED


@pytest.mark.parametrize("fixture_name", ["user_prompt_submit", "pre_tool_use", "post_tool_use"])
def test_activity_events_make_the_session_work(tracker, fixture_name):
    send(tracker, fixture_name)

    assert tracker.sessions["s1"].state == SessionState.WORKING
    assert tracker.project_states()["api"] == ProjectState.WORKING


def test_permission_request_makes_the_session_wait(tracker):
    send(tracker, "user_prompt_submit")
    send(tracker, "permission_request")

    assert tracker.sessions["s1"].state == SessionState.WAITING
    assert tracker.project_states()["api"] == ProjectState.WAITING


def test_permission_prompt_notification_makes_the_session_wait(tracker):
    send(tracker, "user_prompt_submit")
    send(tracker, "notification_permission_prompt")

    assert tracker.sessions["s1"].state == SessionState.WAITING


def test_elicitation_dialog_notification_makes_the_session_wait(tracker):
    send(tracker, "user_prompt_submit")
    tracker.apply("api", "s1", "Notification", "elicitation_dialog")

    assert tracker.sessions["s1"].state == SessionState.WAITING


def test_other_notification_types_have_no_effect(tracker):
    send(tracker, "user_prompt_submit")
    send(tracker, "notification_idle_prompt")

    assert tracker.sessions["s1"].state == SessionState.WORKING


def test_tool_use_after_permission_request_goes_back_to_working(tracker):
    send(tracker, "permission_request")
    send(tracker, "post_tool_use")

    assert tracker.sessions["s1"].state == SessionState.WORKING


def test_stop_makes_the_session_stopped(tracker):
    send(tracker, "user_prompt_submit")
    send(tracker, "stop")

    assert tracker.sessions["s1"].state == SessionState.STOPPED
    assert tracker.project_states()["api"] == ProjectState.STOPPED


def test_session_start_of_an_existing_session_keeps_its_state_and_refreshes_the_time(
    tracker, clock
):
    send(tracker, "user_prompt_submit")
    clock.advance(10)
    send(tracker, "session_start")

    assert tracker.sessions["s1"].state == SessionState.WORKING
    assert tracker.sessions["s1"].last_event_at == 1010.0


def test_session_end_removes_the_session(tracker):
    send(tracker, "user_prompt_submit")
    send(tracker, "session_end")

    assert tracker.sessions == {}
    assert tracker.project_states()["api"] == ProjectState.STOPPED


def test_session_end_of_unknown_session_is_harmless(tracker):
    send(tracker, "session_end", session_id="desconhecida")

    assert tracker.sessions == {}


def test_state_event_from_unknown_session_creates_it(tracker):
    send(tracker, "pre_tool_use", session_id="comecou-antes")

    assert tracker.sessions["comecou-antes"].state == SessionState.WORKING


def test_unknown_event_name_has_no_effect_not_even_on_last_event_time(tracker, clock):
    send(tracker, "user_prompt_submit")
    clock.advance(10)
    tracker.apply("api", "s1", "CwdChanged")
    send(tracker, "notification_idle_prompt")

    assert tracker.sessions["s1"].last_event_at == 1000.0


def test_accepted_event_refreshes_last_event_time(tracker, clock):
    send(tracker, "user_prompt_submit")
    clock.advance(10)
    send(tracker, "post_tool_use")

    assert tracker.sessions["s1"].last_event_at == 1010.0


def test_session_keeps_only_what_the_state_needs():
    assert {field.name for field in fields(Session)} == {
        "session_id",
        "project",
        "state",
        "last_event_at",
    }


def test_project_state_prioritizes_waiting_then_working_then_stopped(tracker):
    send(tracker, "session_start", session_id="parada")
    assert tracker.project_states()["api"] == ProjectState.STOPPED

    send(tracker, "user_prompt_submit", session_id="trabalhando")
    assert tracker.project_states()["api"] == ProjectState.WORKING

    send(tracker, "permission_request", session_id="esperando")
    assert tracker.project_states()["api"] == ProjectState.WAITING

    send(tracker, "stop", session_id="esperando")
    assert tracker.project_states()["api"] == ProjectState.WORKING


def test_sessions_of_different_projects_do_not_mix(tracker):
    send(tracker, "permission_request", session_id="a", project="api")
    send(tracker, "user_prompt_submit", session_id="b", project="site")

    assert tracker.project_states() == {
        "api": ProjectState.WAITING,
        "site": ProjectState.WORKING,
    }


def test_last_event_received_wins_even_when_it_looks_out_of_order(tracker):
    send(tracker, "stop")
    send(tracker, "user_prompt_submit")
    assert tracker.sessions["s1"].state == SessionState.WORKING

    send(tracker, "permission_request")
    send(tracker, "pre_tool_use")
    send(tracker, "stop")
    assert tracker.sessions["s1"].state == SessionState.STOPPED


def test_known_session_stays_in_the_project_where_it_started(tracker):
    send(tracker, "user_prompt_submit", project="api")

    send(tracker, "permission_request", project=None)
    assert tracker.sessions["s1"].project == "api"
    assert tracker.project_states() == {"api": ProjectState.WAITING, "site": ProjectState.STOPPED}

    send(tracker, "stop", project="site")
    assert tracker.sessions["s1"].project == "api"
    assert tracker.project_states() == {"api": ProjectState.STOPPED, "site": ProjectState.STOPPED}


def test_unknown_session_without_project_is_ignored_and_nothing_is_stored(tracker):
    send(tracker, "user_prompt_submit", session_id="de-fora", project=None)

    assert tracker.sessions == {}
    assert set(tracker.project_states().values()) == {ProjectState.STOPPED}


def test_waiting_session_wins_over_a_working_one_until_it_stops(tracker):
    send(tracker, "user_prompt_submit", session_id="trabalhando")
    send(tracker, "permission_request", session_id="esperando")
    assert tracker.project_states()["api"] == ProjectState.WAITING

    send(tracker, "stop", session_id="esperando")
    assert tracker.project_states()["api"] == ProjectState.WORKING


def test_project_is_stopped_when_all_its_sessions_are_stopped(tracker):
    send(tracker, "session_start", session_id="a")
    send(tracker, "user_prompt_submit", session_id="b")
    send(tracker, "stop", session_id="b")

    assert tracker.project_states()["api"] == ProjectState.STOPPED


def test_session_that_ended_no_longer_counts_for_the_project(tracker):
    send(tracker, "user_prompt_submit", session_id="trabalhando")
    send(tracker, "permission_request", session_id="esperando")

    send(tracker, "session_end", session_id="esperando")

    assert tracker.project_states()["api"] == ProjectState.WORKING


@pytest.mark.parametrize("fixture_name", ["user_prompt_submit", "permission_request"])
def test_active_session_without_events_past_the_limit_shows_no_signal(tracker, clock, fixture_name):
    send(tracker, fixture_name)

    clock.advance(301)

    assert tracker.project_states()["api"] == ProjectState.NO_SIGNAL


def test_session_exactly_at_the_limit_is_still_active(tracker, clock):
    send(tracker, "user_prompt_submit")

    clock.advance(300)

    assert tracker.project_states()["api"] == ProjectState.WORKING


@pytest.mark.parametrize("fixture_name", ["session_start", "stop"])
def test_stopped_session_never_turns_into_no_signal(tracker, clock, fixture_name):
    send(tracker, fixture_name)

    clock.advance(100000)

    assert tracker.project_states()["api"] == ProjectState.STOPPED


def test_no_signal_is_only_shown_and_the_stored_state_does_not_change(tracker, clock):
    send(tracker, "user_prompt_submit")

    clock.advance(301)

    assert tracker.project_states()["api"] == ProjectState.NO_SIGNAL
    assert tracker.sessions["s1"].state == SessionState.WORKING


@pytest.mark.parametrize(
    ("fixture_name", "expected"),
    [
        ("user_prompt_submit", ProjectState.WORKING),
        ("permission_request", ProjectState.WAITING),
        ("stop", ProjectState.STOPPED),
    ],
)
def test_new_event_takes_the_session_out_of_no_signal(tracker, clock, fixture_name, expected):
    send(tracker, "user_prompt_submit")
    clock.advance(301)
    assert tracker.project_states()["api"] == ProjectState.NO_SIGNAL

    send(tracker, fixture_name)

    assert tracker.project_states()["api"] == expected


def test_project_priority_with_a_silent_session(tracker, clock):
    send(tracker, "user_prompt_submit", session_id="muda")
    send(tracker, "stop", session_id="parada")
    clock.advance(301)
    assert tracker.project_states()["api"] == ProjectState.NO_SIGNAL

    send(tracker, "user_prompt_submit", session_id="trabalhando")
    assert tracker.project_states()["api"] == ProjectState.WORKING

    send(tracker, "permission_request", session_id="esperando")
    assert tracker.project_states()["api"] == ProjectState.WAITING


def test_silence_limit_is_counted_per_session(tracker, clock):
    send(tracker, "user_prompt_submit", session_id="antiga")
    clock.advance(200)
    send(tracker, "user_prompt_submit", session_id="recente")
    clock.advance(150)

    assert tracker.sessions["antiga"].last_event_at == 1000.0
    assert tracker.project_states()["api"] == ProjectState.WORKING
