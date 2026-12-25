from pathlib import Path


def find_project(cwd, projects):
    folder = absolute_folder(cwd)
    if folder is None:
        return None
    containing = [project for project in projects if folder.is_relative_to(project.path)]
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
