import secrets
from dataclasses import dataclass, field

from agentboard.projects import absolute_folder, deepest_containing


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


# o que liga a visualização e prova quem pede. o token vive na memória deste processo (e no
# arquivo do token, que `token_file.py` grava). só `rotate_token` o troca. o controle (digitar na
# sessão) é outra opção, mas só existe junto da visualização
@dataclass
class TerminalAccess:
    enabled: bool = False
    token: str | None = field(default=None, repr=False)
    allowed_origins: frozenset = frozenset()
    control: bool = field(default=False, repr=False)

    def __post_init__(self):
        if self.control and not self.enabled:
            raise ValueError("o controle precisa da visualização")

    @classmethod
    def disabled(cls):
        return cls()

    @classmethod
    def enabled_for(cls, port, control=False):
        origins = frozenset({f"http://127.0.0.1:{port}", f"http://localhost:{port}"})
        return cls(
            enabled=True,
            token=secrets.token_urlsafe(32),
            allowed_origins=origins,
            control=control,
        )

    def rotate_token(self):
        self.token = secrets.token_urlsafe(32)

    def accepts_token(self, candidate):
        if not self.enabled or self.token is None or not isinstance(candidate, str):
            return False
        return secrets.compare_digest(candidate.encode(), self.token.encode())

    def accepts_origin(self, origin):
        return isinstance(origin, str) and origin in self.allowed_origins
