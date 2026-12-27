import time

import pytest
from conftest import load_event, post_event
from fastapi.testclient import TestClient

from cidadolandia.api import create_app
from cidadolandia.tracker import ProjectState

MARCADOR = "MARCADOR-NAO-GRAVAR"


def test_valid_event_answers_204_with_empty_body_and_changes_the_state(client, tracker, api_dir):
    response = post_event(client, "user_prompt_submit", cwd=str(api_dir))

    assert response.status_code == 204
    assert response.content == b""
    assert tracker.project_states()["api"] == ProjectState.WORKING


def test_event_sequence_walks_through_the_states(client, tracker, api_dir):
    cwd = str(api_dir)

    post_event(client, "user_prompt_submit", cwd=cwd)
    assert tracker.project_states()["api"] == ProjectState.WORKING

    post_event(client, "permission_request", cwd=cwd)
    assert tracker.project_states()["api"] == ProjectState.WAITING

    post_event(client, "stop", cwd=cwd)
    assert tracker.project_states()["api"] == ProjectState.STOPPED


def test_notification_event_uses_the_notification_type(client, tracker, api_dir):
    cwd = str(api_dir)
    post_event(client, "user_prompt_submit", cwd=cwd)

    post_event(client, "notification_idle_prompt", cwd=cwd)
    assert tracker.project_states()["api"] == ProjectState.WORKING

    post_event(client, "notification_permission_prompt", cwd=cwd)
    assert tracker.project_states()["api"] == ProjectState.WAITING


def test_extra_fields_in_the_body_are_ignored(client, tracker, api_dir):
    response = post_event(client, "stop", cwd=str(api_dir), campo_novo={"qualquer": "coisa"})

    assert response.status_code == 204


def test_unknown_event_type_answers_204_without_effect(client, tracker, api_dir):
    response = post_event(client, "session_start", cwd=str(api_dir), hook_event_name="CwdChanged")

    assert response.status_code == 204
    assert tracker.sessions == {}


@pytest.mark.parametrize("missing_field", ["session_id", "cwd", "hook_event_name"])
def test_event_without_a_required_field_answers_fixed_422_and_changes_nothing(
    client, tracker, api_dir, missing_field
):
    event = load_event("user_prompt_submit", cwd=str(api_dir), prompt=MARCADOR)
    del event[missing_field]

    response = client.post("/events", json=event)

    assert response.status_code == 422
    assert response.json() == {"detail": "evento inválido"}
    assert MARCADOR not in response.text
    assert str(api_dir) not in response.text
    assert tracker.sessions == {}


def test_invalid_json_answers_the_same_fixed_422(client, tracker):
    response = client.post(
        "/events",
        content=f'{{"prompt": "{MARCADOR}"',
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "evento inválido"}
    assert MARCADOR not in response.text
    assert tracker.sessions == {}


def test_host_that_is_not_local_is_refused_with_400(client, tracker, api_dir):
    response = client.post(
        "/events",
        json=load_event("user_prompt_submit", cwd=str(api_dir)),
        headers={"host": "exemplo.com"},
    )

    assert response.status_code == 400
    assert tracker.sessions == {}


@pytest.mark.parametrize("host", ["localhost", "localhost:8765", "127.0.0.1:8765"])
def test_local_hosts_are_accepted(client, api_dir, host):
    response = client.post(
        "/events",
        json=load_event("user_prompt_submit", cwd=str(api_dir)),
        headers={"host": host},
    )

    assert response.status_code == 204


def test_known_session_with_cwd_outside_any_project_keeps_updating_its_project(
    client, tracker, api_dir
):
    post_event(client, "user_prompt_submit", cwd=str(api_dir))

    response = post_event(client, "permission_request", cwd="/pasta/fora/de/tudo")

    assert response.status_code == 204
    assert tracker.project_states()["api"] == ProjectState.WAITING


def test_app_draws_the_table_while_it_runs(config, tracker):
    written = []
    app = create_app(config, tracker, write=written.append)

    with TestClient(app, base_url="http://127.0.0.1"):
        deadline = time.monotonic() + 3
        while not written and time.monotonic() < deadline:
            time.sleep(0.01)

    assert written
    assert "api" in written[0]
    assert "parado" in written[0]


def test_the_screen_is_the_same_as_always_without_a_notice(config, tracker):
    plain = []
    app = create_app(config, tracker, write=plain.append)

    with TestClient(app, base_url="http://127.0.0.1"):
        deadline = time.monotonic() + 3
        while not plain and time.monotonic() < deadline:
            time.sleep(0.01)

    assert plain[0].endswith("\n")
    assert "Terminais ao vivo" not in plain[0]
    assert not plain[0].endswith("\n\n")


def test_the_notice_is_drawn_after_the_projects(config, tracker):
    written = []
    notice = "Terminais ao vivo ligados. Abra: http://127.0.0.1:8765/#token=abc"
    app = create_app(config, tracker, write=written.append, notice=notice)

    with TestClient(app, base_url="http://127.0.0.1"):
        deadline = time.monotonic() + 3
        while not written and time.monotonic() < deadline:
            time.sleep(0.01)

    assert written[0].endswith(f"\n\n{notice}\n")
    assert written[0].index("site") < written[0].index(notice)


def test_events_from_a_worktree_count_in_the_same_project(client, tracker, api_dir, tmp_path):
    (api_dir / ".git" / "worktrees" / "wt").mkdir(parents=True)
    worktree = tmp_path / "fora" / "wt"
    worktree.mkdir(parents=True)
    (worktree / ".git").write_text(f"gitdir: {api_dir}/.git/worktrees/wt\n")

    post_event(client, "user_prompt_submit", cwd=str(api_dir), session_id="principal")
    post_event(client, "permission_request", cwd=str(worktree), session_id="worktree")

    assert tracker.project_states() == {
        "api": ProjectState.WAITING,
        "site": ProjectState.STOPPED,
    }
    assert set(tracker.sessions) == {"principal", "worktree"}


@pytest.mark.parametrize("fixture_name", ["user_prompt_submit", "permission_request", "stop"])
def test_event_from_an_unregistered_folder_leaves_no_trace(
    client, tracker, make_project_dir, fixture_name
):
    unregistered = make_project_dir("nao-cadastrada").resolve()
    before = tracker.project_states()

    response = post_event(client, fixture_name, cwd=str(unregistered), session_id="sessao-de-fora")

    assert response.status_code == 204
    assert response.content == b""
    assert tracker.project_states() == before
    assert tracker.sessions == {}
    assert str(unregistered) not in repr(vars(tracker))
    assert "sessao-de-fora" not in repr(vars(tracker))
    assert str(unregistered) not in repr(vars(client.app.state))
