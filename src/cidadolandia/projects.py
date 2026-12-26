from pathlib import Path

GITDIR_PREFIX = "gitdir:"


def find_project(cwd, projects):
    folder = absolute_folder(cwd)
    if folder is None:
        return None
    places = [folder]
    repository = main_repository_of_worktree(folder)
    if repository is not None:
        places.append(repository)
    return deepest_containing(places, projects)


def deepest_containing(places, projects):
    containing = [
        project
        for project in projects
        if any(place.is_relative_to(project.path) for place in places)
    ]
    return max(containing, key=lambda project: len(project.path.parts), default=None)


def absolute_folder(cwd):
    if not cwd:
        return None
    path = Path(cwd)
    if not path.is_absolute():
        return None
    try:
        return path.resolve()
    except (OSError, ValueError):
        return None


# só lê arquivos: aqui o servidor observa e nunca executa comandos, nem o git
def main_repository_of_worktree(folder):
    for directory in (folder, *folder.parents):
        git_path = directory / ".git"
        if git_path.is_file():
            return read_main_repository(git_path)
        if git_path.exists():
            return None
    return None


# numa worktree o .git é um arquivo com "gitdir: <repositório>/.git/worktrees/<nome>"
def read_main_repository(git_file):
    try:
        lines = git_file.read_text().splitlines()
        if not lines or not lines[0].startswith(GITDIR_PREFIX):
            return None
        value = lines[0][len(GITDIR_PREFIX) :].strip()
        if not value:
            return None
        worktree_data = (git_file.parent / value).resolve()
    except (OSError, ValueError):
        return None
    worktrees_folder = worktree_data.parent
    if worktrees_folder.name != "worktrees" or worktrees_folder.parent.name != ".git":
        return None
    return worktrees_folder.parent.parent
