import re
from pathlib import Path

WEB_DIR = Path(__file__).parent.parent / "src" / "cidadolandia" / "web"

STATE_COLORS = {
    "working": "#1d4ed8",
    "waiting": "#f59e0b",
    "stopped": "#15803d",
    "no_signal": "#4b5563",
    "unknown": "#374151",
}


# watcher.js entra aqui quando nascer, na história 2
SCRIPTS = ["state.js", "main.js"]


def read_web_file(name):
    return (WEB_DIR / name).read_text()


def css_rule_for(selector):
    css = read_web_file("screen.css")
    match = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert match, f"sem regra para {selector}"
    return match.group(1)


def test_root_serves_the_page(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    assert 'lang="pt-BR"' in html
    assert "<title>Cidadolândia</title>" in html
    assert '<link rel="icon" href="data:,">' in html
    assert "<ul" in html
    assert 'role="alert"' in html
    assert '<script type="module" src="main.js"></script>' in html


def test_the_stylesheet_is_served_as_css(client):
    response = client.get("/screen.css")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/css")


def test_the_scripts_are_served_as_javascript(client):
    for name in SCRIPTS:
        response = client.get(f"/{name}")

        assert response.status_code == 200, name
        assert response.headers["content-type"].startswith("text/javascript"), name


def test_unknown_path_answers_404(client):
    assert client.get("/nao-existe").status_code == 404


def test_root_does_not_accept_post(client):
    assert client.post("/").status_code == 405


def test_root_refuses_a_host_that_is_not_local(client):
    assert client.get("/", headers={"host": "exemplo.com"}).status_code == 400


def test_each_state_has_its_background_color_in_the_css():
    for state, color in STATE_COLORS.items():
        rule = css_rule_for(f'[data-state="{state}"]')

        assert f"background: {color}" in rule or f"background-color: {color}" in rule, state


def test_the_page_writes_no_inline_style_or_inline_script():
    html = read_web_file("index.html")

    assert "style=" not in html
    assert not re.search(r"<script(?![^>]*\bsrc=)", html)


def test_the_main_script_only_changes_classes_attributes_and_text():
    main = read_web_file("main.js")

    assert ".style." not in main
    assert "innerHTML" not in main
