import pytest
from conftest import load_event, post_event
from fastapi.testclient import TestClient
from test_city_images import EXPECTED_IMAGES

from cidadolandia.api import create_app
from cidadolandia.config import Config
from cidadolandia.snapshot import build_snapshot
from cidadolandia.tracker import Tracker

SECURITY_HEADERS = {
    "content-security-policy": "default-src 'self'",
    "x-content-type-options": "nosniff",
}


def test_state_answers_json_without_cache_with_one_item_per_project_in_config_order(client):
    response = client.get("/state")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {
        "projects": [
            {"name": "api", "state": "stopped", "label": "parado"},
            {"name": "site", "state": "stopped", "label": "parado"},
        ]
    }


def test_state_follows_the_events(client, api_dir):
    post_event(client, "user_prompt_submit", cwd=str(api_dir))

    projects = {item["name"]: item for item in client.get("/state").json()["projects"]}

    assert projects["api"]["state"] == "working"
    assert projects["api"]["label"] == "trabalhando"
    assert projects["site"]["state"] == "stopped"


def test_state_is_always_what_the_tracker_says(client, tracker, clock, api_dir):
    def assert_same_as_tracker():
        assert client.get("/state").json() == build_snapshot(tracker.project_states())

    assert_same_as_tracker()
    post_event(client, "user_prompt_submit", cwd=str(api_dir), session_id="a")
    assert_same_as_tracker()
    post_event(client, "permission_request", cwd=str(api_dir), session_id="b")
    assert_same_as_tracker()
    clock.advance(301)
    assert_same_as_tracker()


def test_state_shows_no_signal_after_the_silence_limit(client, clock, api_dir):
    post_event(client, "user_prompt_submit", cwd=str(api_dir))
    clock.advance(301)

    projects = {item["name"]: item for item in client.get("/state").json()["projects"]}

    assert projects["api"]["state"] == "no_signal"
    assert projects["api"]["label"] == "sem sinal"


def test_state_refuses_a_host_that_is_not_local(client):
    response = client.get("/state", headers={"host": "exemplo.com"})

    assert response.status_code == 400


@pytest.mark.parametrize("host", ["localhost", "localhost:8765", "127.0.0.1:8765"])
def test_state_accepts_local_hosts(client, host):
    response = client.get("/state", headers={"host": host})

    assert response.status_code == 200


def test_state_does_not_accept_post(client):
    response = client.post("/state")

    assert response.status_code == 405


def test_state_and_events_answers_carry_the_security_headers(client, api_dir):
    answers = [
        client.get("/state"),
        client.post("/events", json=load_event("stop", cwd=str(api_dir))),
    ]

    for answer in answers:
        for name, value in SECURITY_HEADERS.items():
            assert answer.headers[name] == value


def client_whose_state_fails(config, tracker):
    def broken():
        raise RuntimeError("falha de teste")

    tracker.project_states = broken
    app = create_app(config, tracker, write=lambda text: None)
    return TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False)


def test_a_failure_building_the_state_answers_500_and_does_not_affect_events(
    config, tracker, api_dir
):
    client = client_whose_state_fails(config, tracker)

    assert client.get("/state").status_code == 500
    assert post_event(client, "user_prompt_submit", cwd=str(api_dir)).status_code == 204


def test_the_500_answer_carries_the_security_headers_and_a_generic_body(config, tracker):
    client = client_whose_state_fails(config, tracker)

    response = client.get("/state")

    assert response.status_code == 500
    assert response.text == "Internal Server Error"
    for name, value in SECURITY_HEADERS.items():
        assert response.headers[name] == value


def test_state_has_no_cors_so_another_origin_cannot_read_it(client):
    response = client.get("/state", headers={"origin": "http://exemplo.com"})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


def test_a_preflight_request_to_state_allows_no_origin(client):
    response = client.options(
        "/state",
        headers={"origin": "http://exemplo.com", "access-control-request-method": "GET"},
    )

    assert "access-control-allow-origin" not in response.headers


def test_state_without_projects_answers_an_empty_list():
    config = Config(projects=(), port=8765, silence_seconds=300)
    app = create_app(config, Tracker([], silence_seconds=300), write=lambda text: None)
    client = TestClient(app, base_url="http://127.0.0.1")

    response = client.get("/state")

    assert response.status_code == 200
    assert response.json() == {"projects": []}


@pytest.mark.parametrize("name", sorted(EXPECTED_IMAGES))
def test_each_image_is_served_as_png_with_the_security_headers(client, name):
    response = client.get(f"/img/{name}")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    for header, value in SECURITY_HEADERS.items():
        assert response.headers[header] == value
    assert response.content.startswith(b"\x89PNG\r\n\x1a\n")


def test_an_image_refuses_a_host_that_is_not_local(client):
    response = client.get("/img/stopped.png", headers={"host": "exemplo.com"})

    assert response.status_code == 400


def test_an_image_that_does_not_exist_answers_404(client):
    assert client.get("/img/nao-existe.png").status_code == 404


def test_an_image_does_not_accept_post(client):
    assert client.post("/img/stopped.png").status_code == 405
