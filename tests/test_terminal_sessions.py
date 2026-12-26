from cidadolandia.config import Project
from cidadolandia.terminals import ProjectSession, sessions_of_project
from cidadolandia.tmux import TmuxSession


def session(name, path):
    return TmuxSession(name, 200, 50, path)


def test_a_session_in_the_project_folder_belongs_to_the_project(api_dir):
    projects = [Project("api", api_dir)]

    result = sessions_of_project(projects, "api", [session("dev", api_dir)])

    assert result == [ProjectSession("dev", 200, 50)]


def test_a_session_in_a_subfolder_belongs_to_the_project(api_dir):
    projects = [Project("api", api_dir)]

    result = sessions_of_project(projects, "api", [session("dev", api_dir / "src" / "pacote")])

    assert [s.name for s in result] == ["dev"]


def test_the_sessions_come_in_the_order_they_were_received(api_dir):
    projects = [Project("api", api_dir)]
    received = [session("b", api_dir), session("a", api_dir), session("c", api_dir)]

    assert [s.name for s in sessions_of_project(projects, "api", received)] == ["b", "a", "c"]


def test_a_session_in_a_nested_project_belongs_only_to_the_deepest_one(api_dir):
    inner = Project("pacote", api_dir / "pacote")
    projects = [Project("api", api_dir), inner]
    received = [session("dev", api_dir / "pacote" / "src")]

    assert sessions_of_project(projects, "pacote", received) == [ProjectSession("dev", 200, 50)]
    assert sessions_of_project(projects, "api", received) == []


def test_a_session_outside_the_project_is_left_out(api_dir, make_project_dir):
    projects = [Project("api", api_dir)]

    assert sessions_of_project(projects, "api", [session("x", make_project_dir("outra"))]) == []


def test_a_symbolic_link_into_the_project_is_resolved(api_dir, tmp_path):
    link = tmp_path / "atalho"
    link.symlink_to(api_dir)
    projects = [Project("api", api_dir)]

    assert [s.name for s in sessions_of_project(projects, "api", [session("dev", link)])] == ["dev"]


def test_a_folder_that_only_starts_with_the_same_name_is_not_the_project(api_dir, make_project_dir):
    projects = [Project("api", api_dir)]

    assert sessions_of_project(projects, "api", [session("x", make_project_dir("api2"))]) == []


def test_an_unknown_project_has_no_sessions(api_dir):
    projects = [Project("api", api_dir)]

    assert sessions_of_project(projects, "nao-existe", [session("dev", api_dir)]) == []


def test_a_session_in_a_git_worktree_outside_the_project_is_not_the_project_s(
    api_dir, make_project_dir
):
    worktree = make_project_dir("worktree-fora")
    (worktree / ".git").write_text(f"gitdir: {api_dir}/.git/worktrees/wt\n")
    (api_dir / ".git" / "worktrees" / "wt").mkdir(parents=True)
    projects = [Project("api", api_dir)]

    assert sessions_of_project(projects, "api", [session("wt", worktree)]) == []


def test_the_result_never_shows_a_folder(api_dir):
    projects = [Project("api", api_dir)]

    result = sessions_of_project(projects, "api", [session("dev", api_dir / "src")])

    assert str(api_dir) not in repr(result)
    assert "path" not in repr(result)
