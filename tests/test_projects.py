import os
import subprocess

import pytest

from cidadolandia.config import Project
from cidadolandia.projects import deepest_containing, find_project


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


@pytest.fixture
def repository(make_project_dir):
    path = make_project_dir("principal").resolve()
    (path / ".git" / "worktrees" / "wt").mkdir(parents=True)
    return Project("principal", path)


def make_worktree(parent, repository, name="wt", gitdir=None):
    worktree = parent / name
    worktree.mkdir(parents=True)
    gitdir = gitdir or f"{repository.path}/.git/worktrees/wt"
    (worktree / ".git").write_text(f"gitdir: {gitdir}\n")
    return worktree.resolve()


def test_worktree_outside_the_project_folder_finds_the_project(repository, tmp_path):
    worktree = make_worktree(tmp_path / "fora", repository)

    assert find_project(str(worktree), [repository]) == repository


def test_subfolder_of_a_worktree_finds_the_project(repository, tmp_path):
    worktree = make_worktree(tmp_path / "fora", repository)

    assert find_project(str(worktree / "src" / "pacote"), [repository]) == repository


def test_worktree_with_relative_gitdir_finds_the_project(repository, tmp_path):
    worktree = make_worktree(
        tmp_path / "fora", repository, gitdir="../../projetos/principal/.git/worktrees/wt"
    )

    assert find_project(str(worktree), [repository]) == repository


def test_worktree_of_an_unregistered_repository_finds_nothing(
    repository, make_project_dir, tmp_path
):
    outro = Project("outro", make_project_dir("outro").resolve())
    (outro.path / ".git" / "worktrees" / "wt").mkdir(parents=True)
    worktree = make_worktree(tmp_path / "fora", outro)

    assert find_project(str(worktree), [repository]) is None


@pytest.mark.parametrize(
    "conteudo",
    [
        "isto não é um gitdir",
        "gitdir:",
        "gitdir: /um/caminho/qualquer",
        "gitdir: /x/.git/modules/y",
    ],
)
def test_malformed_git_file_finds_nothing_and_does_not_fail(repository, tmp_path, conteudo):
    pasta = tmp_path / "estranha"
    pasta.mkdir()
    (pasta / ".git").write_text(conteudo)

    assert find_project(str(pasta), [repository]) is None


def test_folder_without_git_inside_the_project_still_finds_it_by_containment(repository):
    assert find_project(str(repository.path / "docs"), [repository]) == repository


def test_worktree_is_recognized_without_running_any_command(repository, tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("não pode executar comando")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(os, "system", forbidden)
    worktree = make_worktree(tmp_path / "fora", repository)

    assert find_project(str(worktree), [repository]) == repository


def test_deepest_containing_finds_the_project_of_the_folder_itself(api):
    assert deepest_containing([api.path], [api]) == api


def test_deepest_containing_finds_the_project_of_a_subfolder(api):
    assert deepest_containing([api.path / "src" / "pacote"], [api]) == api


def test_deepest_containing_prefers_the_nested_project_in_any_list_order(make_project_dir):
    mono = Project("mono", make_project_dir("mono").resolve())
    pacote = Project("pacote", (mono.path / "pacote").resolve())
    pacote.path.mkdir()

    assert deepest_containing([pacote.path / "src"], [mono, pacote]) == pacote
    assert deepest_containing([pacote.path / "src"], [pacote, mono]) == pacote


def test_deepest_containing_ignores_a_folder_outside_every_project(api, make_project_dir):
    assert deepest_containing([make_project_dir("outra").resolve()], [api]) is None


def test_deepest_containing_does_not_match_a_folder_that_only_shares_the_name_start(
    api, make_project_dir
):
    assert deepest_containing([make_project_dir("api2").resolve()], [api]) is None


def test_deepest_containing_with_no_places_finds_nothing(api):
    assert deepest_containing([], [api]) is None
