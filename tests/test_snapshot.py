import pytest

from cidadolandia.snapshot import build_snapshot
from cidadolandia.tracker import ProjectState


@pytest.mark.parametrize(
    ("state", "value", "label"),
    [
        (ProjectState.WORKING, "working", "trabalhando"),
        (ProjectState.WAITING, "waiting", "esperando você"),
        (ProjectState.STOPPED, "stopped", "parado"),
        (ProjectState.NO_SIGNAL, "no_signal", "sem sinal"),
    ],
)
def test_each_state_becomes_its_value_and_its_portuguese_label(state, value, label):
    snapshot = build_snapshot({"api": state})

    assert snapshot == {"projects": [{"name": "api", "state": value, "label": label}]}


def test_projects_keep_the_order_of_the_given_dict():
    states = {
        "zeta": ProjectState.STOPPED,
        "alfa": ProjectState.WORKING,
        "meio": ProjectState.WAITING,
    }

    snapshot = build_snapshot(states)

    assert [project["name"] for project in snapshot["projects"]] == ["zeta", "alfa", "meio"]


def test_no_projects_gives_an_empty_list():
    assert build_snapshot({}) == {"projects": []}


def test_each_item_has_exactly_name_state_and_label():
    snapshot = build_snapshot({"api": ProjectState.WORKING, "site": ProjectState.STOPPED})

    assert set(snapshot) == {"projects"}
    for project in snapshot["projects"]:
        assert set(project) == {"name", "state", "label"}
