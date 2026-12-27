import hashlib
import re
from pathlib import Path

import pytest

WEB_DIR = Path(__file__).parent.parent / "src" / "agentboard" / "web"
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

    for control in ["<textarea", "<select", "<iframe"]:
        assert control not in html, control
    # o único link é o de voltar às pastas
    assert re.findall(r"<a\b[^>]*>", html) == ['<a id="back-link" href="/">']
    allowed_ids = {
        "token-form",
        "token-input",
        "access-leave",
        "history-open",
        "history-refresh",
        "history-close",
    }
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

    for control in ["<textarea", "<select", "<iframe"]:
        assert control not in html, control
    # entrar, sair e os três do histórico (ver, atualizar, voltar ao terminal), e só eles
    buttons = re.findall(r"<button\b[^>]*>[^<]*</button>", html)
    assert len(buttons) == 5
    assert re.fullmatch(r'<button type="submit">[^<]*</button>', buttons.pop(2))
    assert buttons == [
        '<button id="history-open" type="button">ver o que já foi escrito</button>',
        '<button id="access-leave" type="button">sair</button>',
        '<button id="history-refresh" type="button">atualizar</button>',
        '<button id="history-close" type="button">voltar ao terminal</button>',
    ]
    assert len(re.findall(r"<button\b", html)) == 5
    assert len(re.findall(r"<input\b", html)) == 1
    assert len(re.findall(r"<form\b", html)) == 1
    assert "contenteditable" not in html


# --- feature 006: onde se digita ---

FOUR_STATE_COLORS = ["#1d4ed8", "#f59e0b", "#15803d", "#4b5563"]


def css_rules(name):
    """cada regra do arquivo como (seletores, declarações), sem os comentários."""
    css = re.sub(r"/\*.*?\*/", "", read_web_file(name), flags=re.DOTALL)
    return [
        ([selector.strip() for selector in selectors.split(",")], body.strip())
        for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
    ]


def declarations_for(name, selector):
    bodies = [body for selectors, body in css_rules(name) if selector in selectors]
    assert bodies, f"falta a regra {selector}"
    return " ".join(bodies)


def test_typing_has_a_continuous_4px_outline_on_the_terminal():
    body = declarations_for("terminal.css", 'body[data-keyboard="typing"] #terminal')

    outline = re.search(r"outline:\s*([^;]+);", body).group(1)
    assert "solid" in outline
    assert "4px" in outline


def test_typing_makes_the_keyboard_state_bold():
    body = declarations_for("terminal.css", 'body[data-keyboard="typing"] #keyboard-state')

    assert re.search(r"font-weight:\s*700", body)


def test_the_keyboard_rules_use_no_project_state_color_and_no_motion():
    css = read_web_file("terminal.css")
    keyboard_rules = [
        body for selectors, body in css_rules("terminal.css") if "data-keyboard" in str(selectors)
    ]

    assert keyboard_rules
    for body in keyboard_rules:
        for color in FOUR_STATE_COLORS:
            assert color not in body.lower(), color
        for motion in ["animation", "transition"]:
            assert motion not in body, motion
    assert "@keyframes" not in css


def test_the_frame_hides_the_keyboard_state():
    body = declarations_for("terminal.css", 'body[data-mode="embed"] #keyboard-state')

    assert re.search(r"display:\s*none", body)


def test_the_bar_stays_put_and_only_the_terminal_scrolls_in_the_full_tab():
    body = declarations_for("terminal.css", 'body[data-mode="full"]')

    assert re.search(r"display:\s*flex", body)
    assert re.search(r"flex-direction:\s*column", body)
    html = read_web_file("terminal.html")
    bar = html[html.index('id="terminal-bar"') : html.index("</header>")]
    assert 'id="terminal-name"' in bar
    assert 'id="keyboard-state"' in bar


def test_the_keyboard_texts_are_portuguese_and_show_no_folder_of_the_machine():
    script = read_web_file("terminal-keyboard.js")
    texts = script[
        script.index("const TEXTS = {") : script.index("};", script.index("const TEXTS"))
    ]

    for word in ["Digitando", "teclado", "sessão", "nada", "enviado"]:
        assert word in texts, word
    for folder in ["/Users/", "/home/", "~"]:
        assert folder not in texts, folder
    assert "/Users/" not in script
    assert "/home/" not in script


def test_the_token_form_is_outside_the_terminal_and_the_status_can_take_the_focus():
    html = read_web_file("terminal.html")

    terminal = re.search(r'<div id="terminal"[^>]*>(.*?)</div>', html, re.DOTALL)
    assert terminal.group(1).strip() == ""
    assert 'id="token-form"' not in terminal.group(1)
    assert 'id="token-input"' not in terminal.group(1)
    assert re.search(r'<span[^>]*id="keyboard-state"[^>]*tabindex="-1"', html)


def test_the_way_out_is_written_where_one_types():
    script = read_web_file("terminal-keyboard.js")
    typing = re.search(r"typing: \(where\) => `([^`]*)`", script).group(1)

    assert "Shift+Esc" in typing
    # sem foco, a dica de saída vai no nome acessível do terminal
    assert "Aperte Shift+Esc para sair." in script


def test_a_session_out_of_the_project_has_its_own_text_and_the_ended_look():
    script = read_web_file("terminal.js")

    assert 'left: "Fora do projeto"' in script
    # com a conexão em left a página põe data-state="ended": o contorno duplo vale para os dois
    assert re.search(r'state === "left" \? "ended" : state', script)
    body = declarations_for("terminal.css", 'body[data-state="ended"] #terminal')
    assert "double" in body


# o elemento inteiro, contando as tags iguais abertas dentro dele
def element_from(html, opening):
    tag = opening.group(1)
    depth = 0
    for found in re.finditer(rf"<(/?){tag}\b[^>]*>", html[opening.start() :]):
        depth += -1 if found.group(1) else 1
        if depth == 0:
            return html[opening.start() : opening.start() + found.end()]
    raise AssertionError(f"o <{tag}> não fecha")


ACCESS_HELP = (
    "Copie o link que o servidor mostra no terminal onde ele foi iniciado, ou só o token. "
    "O acesso vale 8 horas neste navegador."
)


@pytest.mark.parametrize("page", ["index.html", "terminal.html"])
def test_both_pages_have_the_access_bar_and_the_enter_form(page):
    html = read_web_file(page)

    opening = re.search(r'<([a-z]+) id="access"([^>]*)>', html)
    assert opening, "falta o #access"
    assert "hidden" in opening.group(2)
    bar = element_from(html, opening)
    assert 'id="access-until"' in bar
    assert '<button id="access-leave" type="button">Sair</button>' in bar
    form = html[html.index('id="token-form"') : html.index("</form>")]
    assert '<button type="submit">Entrar</button>' in form
    assert ACCESS_HELP in form


def test_the_access_bar_sits_in_the_header_of_each_page():
    index = read_web_file("index.html")
    terminal = read_web_file("terminal.html")

    header = index[index.index("<header>") : index.index("</header>")]
    assert header.index('id="counts"') < header.index('id="access"')
    bar = terminal[terminal.index('id="terminal-bar"') : terminal.index("</header>")]
    assert 'id="access"' in bar


def test_the_access_bar_is_hidden_in_the_frame():
    css = read_web_file("terminal.css")

    group = re.search(r"((?:body\[data-mode=\"embed\"\] [^,{]+,\s*)+[^{]+)\{\s*display: none;", css)
    assert group, "falta o grupo de display: none do quadro"
    assert 'body[data-mode="embed"] #access' in group.group(1)
