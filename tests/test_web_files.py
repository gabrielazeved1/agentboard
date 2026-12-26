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


SCRIPTS = ["state.js", "watcher.js", "main.js"]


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
    # a política default-src 'self' bloqueia o ícone data:, e o navegador reclama no console
    assert "data:" not in html
    assert 'rel="icon"' not in html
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


def test_the_banner_starts_hidden_with_the_exact_texts():
    html = read_web_file("index.html")

    assert re.search(r'<p[^>]*role="alert"[^>]*\bhidden\b', html)
    assert "Sem conexão com o servidor. Tentando reconectar…" in html
    assert "Conectando ao servidor…" in html


def test_the_banner_has_its_colors_and_the_lost_connection_has_a_rule():
    banner = css_rule_for("#connection-banner")

    assert "#991b1b" in banner
    assert "#ffffff" in banner
    assert '[data-connection="lost"]' in read_web_file("screen.css")


def test_a_stale_block_has_its_own_look_apart_from_the_four_states():
    rule = css_rule_for('[data-connection="lost"] .block')

    assert "#e5e7eb" in rule
    assert "#374151" in rule
    assert "dashed" in rule
    for color in ["#1d4ed8", "#f59e0b", "#15803d", "#4b5563"]:
        assert color not in rule


def test_the_stale_tag_is_hidden_unless_the_connection_is_lost():
    assert "display: none" in css_rule_for(".stale-tag")
    assert "display: inline" in css_rule_for('[data-connection="lost"] .stale-tag')


def test_the_main_script_has_the_texts_of_the_blocks():
    main = read_web_file("main.js")

    assert "desatualizado" in main
    assert "Nenhum projeto cadastrado." in main


def web_files(suffix):
    return sorted(WEB_DIR.glob(f"*{suffix}"))


def test_the_page_has_no_controls_to_send_anything():
    html = read_web_file("index.html").lower()

    for control in ["<button", "<input", "<form", "<textarea", "<select", "<a "]:
        assert control not in html, control


def test_nothing_in_the_page_points_to_an_outside_address():
    for path in WEB_DIR.iterdir():
        text = path.read_text()

        assert "http://" not in text, path.name
        assert "https://" not in text, path.name
    css = read_web_file("screen.css")
    assert "@import" not in css
    assert not re.search(r"url\(\s*[\"']?(https?:)?//", css)


def test_the_scripts_only_make_one_get_to_state():
    scripts = {path.name: path.read_text() for path in web_files(".js")}

    calls = [
        (name, call) for name, text in scripts.items() for call in re.findall(r"fetch\(", text)
    ]
    assert len(calls) == 1
    main = scripts["main.js"]
    assert 'fetch("/state", { cache: "no-store", signal })' in main
    assert "method:" not in main


def test_the_scripts_use_no_other_way_to_talk_to_the_network_or_to_store_things():
    forbidden = [
        "POST",
        "PUT",
        "DELETE",
        "PATCH",
        "XMLHttpRequest",
        "WebSocket",
        "EventSource",
        "sendBeacon",
        "localStorage",
        "sessionStorage",
        "document.cookie",
        "console.",
    ]
    for path in web_files(".js"):
        text = path.read_text()
        for word in forbidden:
            assert word not in text, f"{word} em {path.name}"


def test_favicon_answers_204_without_content_so_there_is_no_404(client):
    response = client.get("/favicon.ico")

    assert response.status_code == 204
    assert response.content == b""
    assert response.headers["content-security-policy"] == "default-src 'self'"
