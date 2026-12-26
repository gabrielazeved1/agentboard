import re
import tomllib
from pathlib import Path

REPO = Path(__file__).parent.parent
WEB_DIR = REPO / "src" / "cidadolandia" / "web"


def matches(path, pattern):
    # como o setuptools: um * não atravessa pasta, só ** atravessa
    regex = re.escape(pattern).replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
    return re.fullmatch(regex, path) is not None


def uncovered(paths, patterns):
    return [path for path in paths if not any(matches(path, pattern) for pattern in patterns)]


def package_data_patterns():
    pyproject = tomllib.loads((REPO / "pyproject.toml").read_text())
    return pyproject["tool"]["setuptools"]["package-data"]["cidadolandia"]


def test_a_star_pattern_does_not_reach_into_a_subfolder():
    assert uncovered(["web/main.js", "web/img/a.png"], ["web/*"]) == ["web/img/a.png"]
    assert uncovered(["web/main.js", "web/img/a.png"], ["web/*", "web/img/*"]) == []


def test_every_file_under_web_is_covered_by_the_package_data():
    paths = [
        f"web/{path.relative_to(WEB_DIR).as_posix()}"
        for path in sorted(WEB_DIR.rglob("*"))
        if path.is_file()
    ]

    assert paths, "a pasta web está vazia"
    assert uncovered(paths, package_data_patterns()) == []


def test_the_package_data_covers_the_images_folder():
    assert "web/img/*" in package_data_patterns()
