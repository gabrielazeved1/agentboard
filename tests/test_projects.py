import pytest
from cidadolandia.projects import find_project

from cidadolandia.config import Project


@pytest.fixture
def api(make_project_dir):
    return Project("api", make_project_dir("api").resolve())


def test_cwd_equal_to_the_project_folder_finds_the_project(api):
    assert find_project(str(api.path), [api]) == api


def test_subfolder_of_the_project_finds_the_project(api):
    assert find_project(str(api.path / "src" / "pacote"), [api]) == api


def test_cwd_that_is_not_resolved_still_finds_the_project(api):
    caminho_com_ponto = f"{api.path}/src/.."

    assert find_project(caminho_com_ponto, [api]) == api


def test_unregistered_folder_finds_nothing(api, make_project_dir):
    outra = make_project_dir("outra")

    assert find_project(str(outra), [api]) is None


def test_folder_with_the_same_prefix_is_not_inside_the_project(api, make_project_dir):
    vizinha = make_project_dir("api-extra")

    assert find_project(str(vizinha), [api]) is None


def test_nested_projects_use_the_most_specific_one(make_project_dir):
    mono = Project("mono", make_project_dir("mono").resolve())
    pacote = Project("pacote", (mono.path / "pacote").resolve())
    pacote.path.mkdir()
    (mono.path / "outro").mkdir()

    assert find_project(str(pacote.path / "src"), [mono, pacote]) == pacote
    assert find_project(str(pacote.path / "src"), [pacote, mono]) == pacote
    assert find_project(str(mono.path / "outro"), [mono, pacote]) == mono


@pytest.mark.parametrize("cwd", ["", "api", "./api", "../api"])
def test_empty_or_relative_cwd_finds_nothing(api, cwd):
    assert find_project(cwd, [api]) is None
