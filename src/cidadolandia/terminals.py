from dataclasses import dataclass

from cidadolandia.projects import absolute_folder, deepest_containing


# a sessão que o navegador vê: nunca leva a pasta da máquina
@dataclass(frozen=True)
class ProjectSession:
    name: str
    columns: int
    rows: int


# não segue worktrees do git: aqui só conta onde a sessão está de fato
def sessions_of_project(projects, project_name, tmux_sessions):
    project = next((p for p in projects if p.name == project_name), None)
    if project is None:
        return []
    return [
        ProjectSession(session.name, session.columns, session.rows)
        for session in tmux_sessions
        if belongs_to(project, session, projects)
    ]


def belongs_to(project, session, projects):
    folder = absolute_folder(str(session.path))
    return folder is not None and deepest_containing([folder], projects) == project
