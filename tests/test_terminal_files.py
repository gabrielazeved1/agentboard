import hashlib
import re
from pathlib import Path

WEB_DIR = Path(__file__).parent.parent / "src" / "cidadolandia" / "web"
ROOT = Path(__file__).parent.parent
THIRD_PARTY = ROOT / "THIRD_PARTY.md"

# @xterm/xterm 6.0.0, copiado sem mudar um byte (specs/005-terminal-ao-vivo/research.md, item 4)
COPIED_HASHES = {
    "xterm.mjs": "b336ec65a086c056d4804b3d4c2347da5663d3f23c3f25be866467bd8857ad59",
    "xterm.css": "854a7c0fb70e8b1a083c16797ab827299fb18744f5ad34f227b48337e33293c6",
    "xterm.LICENSE": "b569f629d00f2626a8100df2a1798210535621e42164dfd426a6fe5aac7b0ccd",
}


def read_web_file(name):
    return (WEB_DIR / name).read_text()


def test_the_copied_files_match_the_recorded_hashes():
    for name, expected in COPIED_HASHES.items():
        assert hashlib.sha256((WEB_DIR / name).read_bytes()).hexdigest() == expected, name


def test_third_party_names_the_origin_the_license_and_every_hash():
    notice = THIRD_PARTY.read_text()

    assert "@xterm/xterm" in notice
    assert "6.0.0" in notice
    assert "MIT" in notice
    for name, expected in COPIED_HASHES.items():
        assert expected in notice, name


def test_the_copied_css_loads_nothing():
    css = read_web_file("xterm.css")

    assert "@import" not in css
    assert "url(" not in css


def test_the_copied_module_does_not_fetch_or_import():
    module = read_web_file("xterm.mjs")

    for word in ["fetch(", "XMLHttpRequest", "import(", "new WebSocket(", "sendBeacon", "eval("]:
        assert word not in module, word


def test_the_mjs_extension_is_served_as_javascript(client):
    response = client.get("/xterm.mjs")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/javascript")


def test_the_terminal_page_structure():
    html = read_web_file("terminal.html")

    assert 'lang="pt-BR"' in html
    for sheet in ["screen.css", "xterm.css", "terminal.css"]:
        assert re.search(rf'<link[^>]*href="{re.escape(sheet)}"', html), sheet
    assert '<script type="module" src="terminal.js"></script>' in html
    assert re.search(r'<p[^>]*id="connection-banner"[^>]*role="alert"[^>]*\bhidden\b', html)
    assert 'id="terminal-bar"' in html
    assert 'id="terminal-name"' in html
    assert re.search(
        r'id="terminal-state"[^>]*role="status"|role="status"[^>]*id="terminal-state"', html
    )
    assert 'id="terminal-message"' in html
    assert 'id="token-form"' in html
    assert re.search(r'id="terminal"[^>]*role="region"|role="region"[^>]*id="terminal"', html)
    assert "Somente leitura" in html


def test_the_terminal_page_writes_no_inline_style_or_inline_script():
    html = read_web_file("terminal.html")

    assert "style=" not in html
    assert not re.search(r"<script(?![^>]*\bsrc=)", html)


def test_the_terminal_page_only_has_the_token_form():
    html = read_web_file("terminal.html").lower()

    for control in ["<textarea", "<select", "<a ", "<iframe"]:
        assert control not in html, control
    allowed_ids = {"token-form", "token-input"}
    for tag in re.finditer(r"<(button|input|form)\b[^>]*>", html):
        found = re.search(r'\bid="([^"]+)"', tag.group(0))
        is_the_submit_button = tag.group(1) == "button" and 'type="submit"' in tag.group(0)
        assert (found and found.group(1) in allowed_ids) or is_the_submit_button, tag.group(0)


def test_the_repository_has_no_node_project():
    assert not (ROOT / "package.json").exists()
    assert not (ROOT / "node_modules").exists()


def test_the_terminal_page_has_the_keyboard_state_in_the_bar_and_a_hint_for_the_frame():
    html = read_web_file("terminal.html")

    keyboard_state = re.search(r'<span[^>]*id="keyboard-state"[^>]*>', html)
    assert keyboard_state, "falta o #keyboard-state"
    assert 'role="status"' in keyboard_state.group(0)
    assert 'tabindex="-1"' in keyboard_state.group(0)
    bar = html[html.index('id="terminal-bar"') : html.index("</header>")]
    assert 'id="keyboard-state"' in bar
    assert bar.index('id="terminal-state"') < bar.index('id="keyboard-state"')
    hint = re.search(r'<p[^>]*id="embed-hint"[^>]*>', html)
    assert hint, "falta o #embed-hint"
    assert re.search(r"\bhidden\b", hint.group(0))
    assert html.index("</header>") < html.index('id="embed-hint"')


def test_the_terminal_page_still_has_no_box_or_button_to_write_commands():
    html = read_web_file("terminal.html").lower()

    for control in ["<textarea", "<select", "<a ", "<iframe"]:
        assert control not in html, control
    assert len(re.findall(r"<button\b", html)) == 1
    assert len(re.findall(r"<input\b", html)) == 1
    assert len(re.findall(r"<form\b", html)) == 1
    assert "contenteditable" not in html
