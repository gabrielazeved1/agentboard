import re
from itertools import combinations
from pathlib import Path

import pytest
from svg_reader import rasterize_symbol, silhouette_difference

from agentboard.display import LABELS

WEB_DIR = Path(__file__).parent.parent / "src" / "agentboard" / "web"

FOUR_STATE_COLORS = ["#1d4ed8", "#f59e0b", "#15803d", "#4b5563"]
STATES = ["working", "waiting", "stopped", "no_signal", "unknown"]
# limites fixados antes de desenhar os ícones: se um não passar, muda-se o ícone, nunca o número
MIN_DIFFERENT_SHARE = 0.20
MIN_FILLED_SHARE = 0.25
MIN_TEXT_CONTRAST = 7

PALETTE_SIZE = 12
MIN_PALETTE_CONTRAST = 3
MIN_COLOR_DISTANCE = 12

SCRIPTS = [
    "state.js",
    "watcher.js",
    "main.js",
    "colors.js",
    "terminals.js",
    "terminal-link.js",
    "access.js",
    "terminal.js",
    "terminal-socket.js",
    "terminal-keyboard.js",
    "terminal-history.js",
    "terminal-fit.js",
    "xterm.mjs",
]


def read_web_file(name):
    return (WEB_DIR / name).read_text()


def web_text_files():
    return sorted(path for path in WEB_DIR.iterdir() if path.suffix in {".html", ".css", ".js"})


def contrast_ratio(foreground, background):
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    def luminance(color):
        red, green, blue = (int(color[i : i + 2], 16) for i in (1, 3, 5))
        return 0.2126 * channel(red) + 0.7152 * channel(green) + 0.0722 * channel(blue)

    lighter, darker = sorted([luminance(foreground), luminance(background)], reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def css_rule_for(selector):
    # o seletor tem de abrir a linha: ".badge" não pode casar com ".folder .badge"
    css = read_web_file("screen.css")
    match = re.search(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert match, f"sem regra para {selector}"
    return match.group(1)


def declared(rule, prop):
    match = re.search(r"(?<![-\w])" + re.escape(prop) + r":\s*([^;]+);", rule)
    assert match, f"a regra não define {prop}: {rule.strip()}"
    return match.group(1).strip()


def web_files(suffix):
    return sorted(WEB_DIR.glob(f"*{suffix}"))


IMAGE_SUFFIXES = {".png", ".svg", ".jpg", ".jpeg", ".gif", ".webp", ".ico"}


def test_web_has_no_image_file():
    everything = sorted(WEB_DIR.rglob("*"))

    assert [path.name for path in everything if path.suffix.lower() in IMAGE_SUFFIXES] == []
    assert [path.name for path in everything if path.is_dir()] == []


def test_root_serves_the_page(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    assert 'lang="pt-BR"' in html
    assert "<title>Agentboard</title>" in html
    # a política default-src 'self' bloqueia o ícone data:, e o navegador reclama no console
    assert "data:" not in html
    assert 'rel="icon"' not in html
    assert '<ul id="folders"' in html
    assert '<template id="folder-template"' in html
    assert re.search(r'<section id="terminal-panel"[^>]*\bhidden\b', html)
    assert 'id="terminal-frame"' in html
    assert 'id="token-form"' in html
    assert 'id="session-buttons"' in html
    assert re.search(r'<ul id="counts"[^>]*aria-label="Projetos por estado"[^>]*\bhidden\b', html)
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


def test_the_page_writes_no_inline_style_or_inline_script():
    html = read_web_file("index.html")

    assert "style=" not in html
    assert not re.search(r"<script(?![^>]*\bsrc=)", html)


def test_the_main_script_only_changes_classes_attributes_and_text():
    main = read_web_file("main.js")

    assert ".style." not in main
    assert "innerHTML" not in main
    assert "createElementNS" not in main


def test_the_banner_starts_hidden_with_the_exact_texts():
    html = read_web_file("index.html")

    assert re.search(r'<p[^>]*role="alert"[^>]*\bhidden\b', html)
    assert "Sem conexão com o servidor. Tentando reconectar…" in html
    assert "Conectando ao servidor…" in html


def test_the_sprite_takes_no_room_in_the_page():
    # um svg inline mantém a linha dele no fluxo, mesmo com 0 de altura, e empurra o título
    assert declared(css_rule_for(".sprite"), "position") == "absolute"


def test_the_hidden_attribute_wins_over_the_display_of_the_counts_and_the_banner():
    # #counts e .count definem display, e um seletor de id ou classe vence [hidden] sem !important
    rule = css_rule_for("[hidden]")

    assert declared(rule, "display") == "none !important"


def test_the_banner_has_its_colors_and_the_lost_connection_has_a_rule():
    banner = css_rule_for("#connection-banner")

    assert "#991b1b" in banner
    assert "#ffffff" in banner
    assert '[data-connection="lost"]' in read_web_file("screen.css")


def test_a_stale_folder_has_its_own_look_apart_from_the_states():
    rule = css_rule_for('body[data-connection="lost"] .folder')

    assert "#e5e7eb" in rule
    assert "dashed" in rule
    for color in FOUR_STATE_COLORS:
        assert color not in rule
    for state in STATES:
        for match in re.finditer(
            r'(?m)^[^{}\n]*\[data-state="' + state + r'"\][^{}]*\{([^}]*)\}',
            read_web_file("screen.css"),
        ):
            assert "dashed" not in match.group(1), state


def test_with_a_lost_connection_the_folders_and_the_counts_are_marked_stale():
    css = read_web_file("screen.css")

    assert re.search(r'(?m)^body\[data-connection="lost"\] \.folder\s*\{', css)
    assert "dashed" in css_rule_for('body[data-connection="lost"] #counts')
    assert re.search(r'(?m)^body\[data-connection="lost"\] \.stale-tag\s*\{', css)
    # o aviso é o próprio #connection-banner, que o main.js mostra tirando o hidden
    assert 'id="connection-banner"' in read_web_file("index.html")
    assert "connection-banner" in read_web_file("main.js")


def test_the_stale_tag_is_hidden_unless_the_connection_is_lost():
    assert "display: none" in css_rule_for(".stale-tag")
    assert "display: inline" in css_rule_for('body[data-connection="lost"] .stale-tag')


def test_the_count_labels_match_the_ones_the_server_sends():
    html = read_web_file("index.html")

    items = re.findall(
        r'<li class="count" data-state="([a-z_]+)"([^>]*)>'
        r'.*?<span class="count-label">([^<]+)</span>',
        html,
        re.DOTALL,
    )

    expected = [(state.value, label) for state, label in LABELS.items()]
    assert [(state, label) for state, _, label in items[:-1]] == expected
    assert [(items[-1][0], items[-1][2])] == [("unknown", "desconhecido")]
    assert all("hidden" not in attributes for _, attributes, _ in items[:-1])
    assert "hidden" in items[-1][1]


def test_the_main_script_has_the_texts_of_the_folders():
    main = read_web_file("main.js")
    html = read_web_file("index.html")

    # a marca de desatualizado vem no modelo da pasta, e o texto de lista vazia vem do script
    assert "desatualizado" in html
    assert "Nenhum projeto cadastrado." in main


NAVIGATION_CONTROL_IDS = {
    "terminal-close",
    "terminal-fullscreen",
    "token-form",
    "token-input",
    "terminal-frame",
    "access-leave",
}
CONTROL_TAG = re.compile(r"<(button|input|form|iframe)\b[^>]*>")


def without_templates(html):
    return re.sub(r"<template\b.*?</template>", "", html, flags=re.DOTALL)


def test_the_page_only_has_the_navigation_controls():
    html = read_web_file("index.html").lower()

    for control in ["<textarea", "<select", "<a "]:
        assert control not in html, control
    for tag in CONTROL_TAG.finditer(without_templates(html)):
        found = re.search(r'\bid="([^"]+)"', tag.group(0))
        is_the_submit_button = tag.group(1) == "button" and 'type="submit"' in tag.group(0)
        assert (found and found.group(1) in NAVIGATION_CONTROL_IDS) or is_the_submit_button, (
            tag.group(0)
        )


def test_the_only_control_inside_a_template_is_the_session_button():
    html = read_web_file("index.html").lower()

    for template in re.findall(r"<template\b.*?</template>", html, flags=re.DOTALL):
        for tag in CONTROL_TAG.finditer(template):
            assert tag.group(1) == "button", tag.group(0)
            assert 'type="button"' in tag.group(0), tag.group(0)
            assert "onclick" not in tag.group(0)


# o xterm.css copiado tem dois comentários com endereço de quem o escreveu. ele sai desta varredura
# e ganha a dele em test_terminal_files.py, que confere que nada nele carrega nada
COPIED_FILES = {"xterm.css", "xterm.mjs", "xterm.LICENSE"}


def test_nothing_in_the_page_points_to_an_outside_address():
    for path in web_text_files():
        if path.name in COPIED_FILES:
            continue
        text = path.read_text()

        assert "http://" not in text, path.name
        assert "https://" not in text, path.name
    css = read_web_file("screen.css")
    assert "@import" not in css
    assert not re.search(r"url\(\s*[\"']?(https?:)?//", css)


def test_the_scripts_only_fetch_the_known_get_calls():
    scripts = {path.name: path.read_text() for path in web_files(".js")}

    calls = [
        (name, call) for name, text in scripts.items() for call in re.findall(r"fetch\(", text)
    ]
    assert sorted(name for name, _ in calls) == [
        "access.js",
        "main.js",
        "terminal-history.js",
        "terminals.js",
        "terminals.js",
    ]
    # o histórico é um GET só com o cookie: sem método, corpo nem cabeçalho
    history = scripts["terminal-history.js"]
    assert "/terminals/history?project=${encodeURIComponent(project)}" in history
    assert '{ cache: "no-store" }' in history
    assert 'fetch("/state", { cache: "no-store", signal })' in scripts["main.js"]
    terminals = scripts["terminals.js"]
    assert 'fetch("/terminals/status", { cache: "no-store", signal })' in terminals
    # a lista de sessões vai só com o cookie, que o navegador manda sozinho: sem cabeçalho nenhum
    sessions = re.search(
        r"fetch\(\s*`/terminals/sessions\?project=\$\{encodeURIComponent\(project\)\}`,"
        r"\s*\{([^}]*)\}",
        terminals,
    )
    assert sessions
    assert re.fullmatch(r"\s*cache: \"no-store\",\s*signal,\s*", sessions.group(1))
    # só o acesso manda algo: entrar e sair, por POST, e o token só no corpo de entrar
    access = scripts["access.js"]
    assert 'fetchImpl("/terminals/access", { cache: "no-store" })' in access
    assert access.count("method:") == 2
    assert access.count('method: "POST"') == 2
    assert access.count("body:") == 1
    assert "body: JSON.stringify({ token })" in access
    for name, text in scripts.items():
        if name != "access.js":
            assert "method:" not in text, name
            assert "body:" not in text, name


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
        "sessionStorage",
        "document.cookie",
        "indexedDB",
        "caches.",
        "navigator.storage",
        "console.",
    ]
    # as duas exceções nomeadas: o script do socket do terminal, que só abre e lê, e o do acesso,
    # que só entra e sai
    allowed = {("WebSocket", "terminal-socket.js"), ("POST", "access.js")}
    for path in web_files(".js"):
        text = path.read_text()
        for word in forbidden:
            if (word, path.name) in allowed:
                continue
            assert word not in text, f"{word} em {path.name}"
        if path.name != "access.js":
            assert "BroadcastChannel" not in text, path.name
    access = read_web_file("access.js")
    assert access.count("POST") == 2
    assert access.count('method: "POST"') == 2
    login = access.index('"/terminals/login"')
    logout = access.index('"/terminals/logout"')
    posts = [match.start() for match in re.finditer(r'method: "POST"', access)]
    assert login < posts[0] < login + 120
    assert logout < posts[1] < logout + 120


def test_local_storage_is_only_used_by_the_color_scripts():
    # o colors.js recebe o armazenamento por parâmetro, então só o main.js o abre
    users = [path.name for path in web_files(".js") if "localStorage" in path.read_text()]

    assert users == ["main.js"]
    assert read_web_file("main.js").count("localStorage") == 1
    assert "storage" in read_web_file("colors.js")


def test_the_color_map_uses_one_key_and_only_get_item_and_set_item():
    colors = read_web_file("colors.js")

    assert re.findall(r'"agentboard\.[a-z]+"', colors) == ['"agentboard.cores"']
    for word in ["removeItem", "clear(", ".key(", "length"]:
        assert word not in colors, word
    lines = colors.splitlines()
    accesses = [i for i, line in enumerate(lines) if re.search(r"\.(getItem|setItem)\(", line)]
    assert len(accesses) == 2
    for index in accesses:
        before = "\n".join(lines[:index])
        assert before.rfind("try {") > before.rfind("catch"), f"acesso fora de try: {lines[index]}"


def test_favicon_answers_204_without_content_so_there_is_no_404(client):
    response = client.get("/favicon.ico")

    assert response.status_code == 204
    assert response.content == b""
    assert response.headers["content-security-policy"] == "default-src 'self'"


def test_the_folders_are_a_wrapping_grid():
    rule = css_rule_for("#folders")

    assert "display: grid" in rule
    assert "auto-fill" in rule


def test_the_css_has_no_scenery_and_no_image():
    css = read_web_file("screen.css")

    for word in ["url(", "background-image", "image-rendering", "@import"]:
        assert word not in css, word


def test_the_page_shows_no_scenery_no_characters_and_no_pixel_art_words():
    for path in web_text_files():
        text = path.read_text().lower()
        for word in ["skyline", "building", "lot", "plate", "pixel"]:
            assert not re.search(rf"\b{word}\b", text), f"{word} em {path.name}"


def test_nothing_in_the_page_moves_or_makes_sound():
    css = read_web_file("screen.css")
    for word in ["@keyframes", "animation", "transition"]:
        assert word not in css, word
    for path in web_text_files():
        text = path.read_text()
        for word in ["Audio", "<audio", "<video"]:
            assert word not in text, f"{word} em {path.name}"


def test_the_sheet_and_the_badge_are_legible_and_wrap_long_names():
    sheet = css_rule_for(".sheet")
    badge = css_rule_for(".badge")

    assert "overflow-wrap: anywhere" in sheet
    assert "min-height" in sheet
    paper = declared(sheet, "background")
    assert contrast_ratio(declared(sheet, "color"), paper) >= MIN_TEXT_CONTRAST
    assert contrast_ratio(declared(badge, "color"), paper) >= MIN_TEXT_CONTRAST


def hex_to_lab(color):
    def linear(value):
        value /= 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(int(color[i : i + 2], 16)) for i in (1, 3, 5))
    x = (0.4124 * red + 0.3576 * green + 0.1805 * blue) / 0.95047
    y = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    z = (0.0193 * red + 0.1192 * green + 0.9505 * blue) / 1.08883

    def curve(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116

    return (116 * curve(y) - 16, 500 * (curve(x) - curve(y)), 200 * (curve(y) - curve(z)))


def palette():
    return [
        declared(css_rule_for(f'.folder[data-color="{index}"]'), "--folder")
        for index in range(PALETTE_SIZE)
    ]


def test_the_palette_size_in_the_script_is_the_number_of_colors_in_the_css():
    declared_size = re.search(r"export const PALETTE_SIZE = (\d+);", read_web_file("state.js"))

    assert declared_size is not None
    assert int(declared_size.group(1)) == PALETTE_SIZE == len(palette())


def test_the_palette_has_12_colors_that_stand_out_from_the_page_and_from_each_other():
    colors = palette()
    page = declared(css_rule_for("body"), "background")

    assert len(set(colors)) == PALETTE_SIZE
    assert not re.search(r'\.folder\[data-color="12"\]', read_web_file("screen.css"))
    for color in colors:
        assert contrast_ratio(color, page) >= MIN_PALETTE_CONTRAST, color
    for first, second in combinations(colors, 2):
        distance = (
            sum((a - b) ** 2 for a, b in zip(hex_to_lab(first), hex_to_lab(second), strict=True))
            ** 0.5
        )
        assert distance >= MIN_COLOR_DISTANCE, (first, second, distance)


def test_the_badge_is_the_same_for_every_folder_color():
    css = read_web_file("screen.css")

    rules = re.findall(r"(?m)^([^{}\n]*\[data-color=[^{}]*)\{([^}]*)\}", css)
    assert len(rules) == PALETTE_SIZE
    for selector, body in rules:
        # a cor do projeto só define a variável do corpo e da aba, e nada do selo nem da folha
        assert selector.strip().endswith("]"), selector
        assert re.findall(r"([-\w]+):", body) == ["--folder"], selector


def test_the_folder_color_never_depends_on_the_state():
    css = read_web_file("screen.css")

    for selector, body in re.findall(r"(?m)^([^{}\n]*\[data-state=[^{}]*)\{([^}]*)\}", css):
        assert "--folder" not in body, selector
        if selector.strip().endswith("]"):
            assert "background" not in body, selector


def px(value):
    if value.endswith("rem"):
        return float(value.removesuffix("rem")) * 16
    return float(value.removesuffix("px"))


def test_the_waiting_folder_keeps_the_same_size_as_the_others():
    # a borda de quem espera é mais grossa, então o padding encolhe o mesmo tanto: a caixa de dentro
    # (e com ela a altura da linha e a quebra do nome) fica igual, e nenhuma pasta muda de lugar
    base = css_rule_for(".folder")
    waiting = css_rule_for('.folder[data-state="waiting"]')
    extra = px(declared(waiting, "border-width")) - px(declared(base, "border").split()[0])
    padding = declared(waiting, "padding")

    assert extra > 0
    assert padding == f"calc({declared(base, 'padding')} - {extra:g}px)"


def test_the_waiting_folder_is_highlighted_without_using_color_alone_or_motion():
    base = css_rule_for(".folder")
    folder = css_rule_for('.folder[data-state="waiting"]')
    badge = css_rule_for('.folder[data-state="waiting"] .badge')

    assert declared(base, "border").startswith("1px solid")
    assert declared(folder, "border-width") == "4px"
    assert contrast_ratio(declared(badge, "color"), declared(badge, "background")) >= (
        MIN_TEXT_CONTRAST
    )
    assert declared(badge, "background") != declared(css_rule_for(".badge"), "background")
    for word in ["animation", "transition"]:
        assert word not in folder + badge


def test_every_folder_can_be_reached_by_the_keyboard():
    html = read_web_file("index.html")

    assert re.search(r'<li class="folder" tabindex="0">', html)
    for path in web_text_files():
        assert not re.search(r'tabindex="[1-9]', path.read_text()), path.name


def test_the_folder_has_a_visible_focus_ring_apart_from_the_waiting_border():
    ring = css_rule_for(".folder:focus-visible")

    assert declared(ring, "outline") == "3px solid #2563eb"
    assert declared(ring, "outline-offset") == "4px"
    assert "border" not in ring.replace("outline", "")


def test_the_focus_ring_still_shows_with_a_lost_connection():
    # a regra de desatualizado também usa outline e é mais específica: sem esta, o foco sumiria
    ring = css_rule_for('body[data-connection="lost"] .folder:focus-visible')

    assert declared(ring, "outline") == "3px solid #2563eb"


def test_the_main_script_never_recreates_a_folder_that_only_changed_state():
    main = read_web_file("main.js")

    assert main.count("createFolder(") == 2
    assert re.search(
        r"for \(const project of plan\.create\) \{\s*const folder = createFolder\(", main
    )
    assert re.search(r"for \(const project of plan\.update\) \{\s*showState\(", main)


def test_the_folder_is_readable_by_a_screen_reader():
    html = read_web_file("index.html")
    template = html[html.index("<template") : html.index("</template>")]

    assert template.count('aria-hidden="true"') == 1
    assert '<svg class="icon" aria-hidden="true" focusable="false">' in template
    assert template.index("folder-name") < template.index("badge-label")
    assert 'role="alert"' in html


# o cabeçalho (título e uma ou duas linhas de contagem) não vem do css, então é uma medida assumida,
# conferida no navegador na verificação do quickstart (passo 4)
HEADER_AND_COUNTS_REM = 8


def test_the_folder_sizes_in_the_css_estimate_that_twelve_fit_in_1280_by_720():
    grid = css_rule_for("#folders")
    column = float(
        re.search(r"minmax\(([\d.]+)rem", declared(grid, "grid-template-columns")).group(1)
    )
    row_gap, column_gap = (float(v.removesuffix("rem")) for v in declared(grid, "gap").split())
    padding = float(declared(css_rule_for("body"), "padding").removesuffix("rem"))
    top = float(declared(grid, "padding").split()[0].removesuffix("rem"))
    folder = css_rule_for(".folder")
    sheet_height = float(declared(css_rule_for(".sheet"), "min-height").removesuffix("rem"))
    # a folha mínima, o padding dos dois lados e a borda de 4 px de quem espera, a mais grossa
    folder_height = sheet_height + 2 * float(declared(folder, "padding").removesuffix("rem"))
    folder_height += (
        2 * px(declared(css_rule_for('.folder[data-state="waiting"]'), "border-width")) / 16
    )
    # com uma linha de nome a mais (quebra de nome longo) a folha cresce cerca de uma linha
    folder_height += 1.25

    width = 1280 / 16 - 2 * padding
    columns = int((width + column_gap) // (column + column_gap))
    rows = -(-12 // columns)
    height = 2 * padding + HEADER_AND_COUNTS_REM + top + rows * folder_height + (rows - 1) * row_gap

    assert columns >= 4, columns
    assert height <= 720 / 16, (columns, rows, height)
    assert float(declared(css_rule_for(".sheet"), "min-height").removesuffix("rem")) >= 4


def test_the_folders_reorganize_in_a_narrow_window():
    columns = declared(css_rule_for("#folders"), "grid-template-columns")
    column = float(re.search(r"minmax\(([\d.]+)rem", columns).group(1))
    padding = float(declared(css_rule_for("body"), "padding").removesuffix("rem"))

    assert "auto-fill" in columns
    assert (column + 2 * padding) * 16 <= 320


def test_the_main_script_builds_the_structure_of_the_contract():
    main = read_web_file("main.js")

    assert 'getElementById("folders")' in main
    assert 'getElementById("folder-template")' in main
    assert "blocks" not in main
    for piece in [
        '"data-name"',
        '"data-state"',
        '".folder-name"',
        '".badge-label"',
        'getElementById("counts")',
        '".count-number"',
        '"data-color"',
        "loadSavedColors",
        "saveColors",
    ]:
        assert piece in main, piece


def symbol_ids():
    return [f"icon-{state}" for state in STATES]


def icon_grids():
    html = read_web_file("index.html")
    return {state: rasterize_symbol(html, f"icon-{state}") for state in STATES}


def test_each_state_has_its_own_icon_symbol_in_the_sprite():
    html = read_web_file("index.html")
    main = read_web_file("main.js")

    for symbol_id in symbol_ids():
        assert f'<symbol id="{symbol_id}"' in html, symbol_id
    assert "#icon-" in main


def test_the_icons_are_inline_in_the_page_so_they_are_loaded_before_the_connection_drops():
    # com o servidor fora do ar não dá para baixar nada: todo <use> aponta para dentro da página
    html = read_web_file("index.html")

    uses = re.findall(r"<use\b[^>]*>", html)
    assert uses
    for use in uses:
        assert re.search(r'\bhref="#icon-[a-z_]+"', use), use
        assert "xlink" not in use, use
    assert 'setAttribute("href", `#icon-' in read_web_file("main.js")


@pytest.mark.parametrize(("first", "second"), list(combinations(STATES, 2)))
def test_each_pair_of_icons_is_told_apart_by_silhouette(first, second):
    grids = icon_grids()

    assert silhouette_difference(grids[first], grids[second]) >= MIN_DIFFERENT_SHARE


@pytest.mark.parametrize("state", STATES)
def test_the_icons_are_silhouettes_of_one_color_that_fill_a_quarter_of_the_frame(state):
    html = read_web_file("index.html")
    sprite = html[html.index("<symbol") : html.rindex("</symbol>")]
    grid = icon_grids()[state]
    filled = sum(cell for row in grid for cell in row) / (len(grid) * len(grid[0]))

    assert filled >= MIN_FILLED_SHARE
    assert not re.search(r"#[0-9a-fA-F]{3,6}", sprite)
    for value in re.findall(r'\b(?:fill|stroke)="([^"]*)"', sprite):
        assert value in {"none", "currentColor"}, value


PANEL_TEXTS = [
    "Fechar terminal",
    "Abrir em tela cheia",
    "Token do servidor",
    "Entrar",
    "Copie o link que o servidor mostra no terminal onde ele foi iniciado, ou só o token. "
    "O acesso vale 8 horas neste navegador.",
    "Somente leitura: o que você digita não chega à sessão.",
    "O token não confere. Copie de novo do terminal onde o servidor foi iniciado.",
    "A visualização de terminais está desligada. "
    "Para ligar, reinicie o servidor com --view-terminals.",
]


def test_the_panel_texts_are_in_portuguese_and_show_no_folder_of_the_machine():
    shown = read_web_file("index.html") + read_web_file("terminals.js")

    for text in PANEL_TEXTS:
        assert text in shown, text
    for path in ("terminals.js", "index.html"):
        assert "/Users/" not in read_web_file(path)
        assert "/home/" not in read_web_file(path)


def own_scripts():
    return {path.name: path.read_text() for path in web_files(".js")}


def function_body(text, start):
    """o corpo da função que começa em `start`, contando as chaves."""
    opening = text.index("{", start)
    depth = 0
    for position in range(opening, len(text)):
        depth += {"{": 1, "}": -1}.get(text[position], 0)
        if depth == 0:
            return text[opening : position + 1]
    raise AssertionError("função sem fim")


def test_the_socket_script_has_two_sends_the_open_message_and_the_input():
    socket = read_web_file("terminal-socket.js")

    assert socket.count(".send(") == 2
    first, second = [match.start() for match in re.finditer(r"\.send\(", socket)]
    # o primeiro continua sendo a abertura, dentro do onopen
    assert socket.index("socket.onopen = () => {") < first < socket.index("socket.onmessage")
    assert 'socket.send(JSON.stringify({ type: "open", project, session, ...modeField }))' in socket
    # o segundo só existe dentro de sendInput, depois de conferir o controle e a conexão ao vivo
    assert "token" not in socket
    send_input = function_body(socket, socket.index("sendInput(text)"))
    assert socket.index("sendInput(text)") < second < socket.index("sendInput(text)") + 400
    assert 'JSON.stringify({ type: "input", data: text })' in send_input
    guard = send_input[: send_input.index(".send(")]
    assert "controlEnabled" in guard
    assert 'state !== "live"' in guard
    assert "return false" in guard
    # nenhuma função exportada devolve o socket nem um jeito de enviar
    exported = re.findall(r"export (?:async )?function (\w+)", socket)
    assert sorted(exported) == [
        "eventForClose",
        "nextTerminalState",
        "openTerminalSocket",
        "socketUrl",
    ]
    returned = socket[socket.rindex("  return {") :]
    assert re.findall(r"^    (\w+)\(", returned, re.MULTILINE) == ["stop", "sendInput"]
    assert "return current" not in returned
    assert "return socket" not in returned
    assert "current" not in returned.split("stop()")[0]


EVERYTHING_THE_USER_DOES = [
    "onData",
    "onBinary",
    "onKey",
    "keydown",
    "keypress",
    "keyup",
    "paste",
    "wheel",
    "contenteditable",
    "beforeinput",
    "execCommand",
]


# o único que ouve o teclado da aba: só o que o controle precisa, e nada do que ele não usa
KEYBOARD_SCRIPT_MAY_USE = {"onData", "keydown", "paste", "wheel"}


def test_no_script_listens_to_what_the_user_types_or_pastes():
    for name, text in own_scripts().items():
        for word in EVERYTHING_THE_USER_DOES:
            # a pasta é um <li>: só o teclado do main.js a ativa com Enter e Espaço, e nada mais
            if name == "main.js" and word == "keydown":
                continue
            if name == "terminal-keyboard.js" and word in KEYBOARD_SCRIPT_MAY_USE:
                continue
            assert word not in text, f"{word} em {name}"
    main = read_web_file("main.js")
    assert main.count('"keydown"') == 1
    assert 'event.key === "Enter" || event.key === " "' in main
    for call in [".paste(", "attachCustomWheelEventHandler", "attachCustomKeyEventHandler"]:
        users = [name for name, text in own_scripts().items() if call in text]
        assert users == ["terminal-keyboard.js"], call


def test_the_terminal_script_makes_the_terminal_read_only():
    script = read_web_file("terminal.js")

    # o xterm só emite dados quando o controle está ligado
    for setting in [
        "disableStdin: !",
        "scrollback: 0",
        "cursorBlink: false",
        'cursorInactiveStyle: "block"',
        "tabIndex = -1",
    ]:
        assert setting in script, setting
    assert "disableStdin: true" not in script.replace("disableStdin: !", "")
    # quem ouve e envia é o módulo do teclado: este script só lhe entrega o jeito de enviar
    assert "onData" not in script
    assert "sendInput(" not in script
    assert script.count("bindKeyboard({") == 1
    call = script.index("bindKeyboard({")
    enclosing = script[script.rindex("\nfunction ", 0, call) : call]
    assert 'document.body.dataset.mode === "full"' in enclosing


def test_the_read_only_notice_is_always_on_the_terminal():
    page = read_web_file("index.html")
    terminal = read_web_file("terminal.html")

    bar_tag = re.search(r'<span class="readonly-tag"[^>]*>Somente leitura</span>', terminal)
    panel_tag = re.search(
        r'<p class="readonly-tag"[^>]*>Somente leitura: o que você digita não chega à sessão\.</p>',
        page,
    )
    assert bar_tag and "hidden" not in bar_tag.group(0)
    assert panel_tag and "hidden" not in panel_tag.group(0)


def test_the_fullscreen_call_has_no_noopener():
    scripts = own_scripts()

    callers = [name for name, text in scripts.items() if "window.open(" in text]
    assert callers == ["terminal-link.js"]
    link = scripts["terminal-link.js"]
    assert link.count("window.open(") == 1
    assert re.search(r"window\.open\(\s*\w+\s*,\s*\w+\s*,\s*\w+\s*\)", link)
    assert 'WINDOW_FEATURES = "popup=yes,' in link
    for name, text in scripts.items():
        assert "noopener" not in text, name


def test_the_token_is_stripped_from_the_address():
    scripts = own_scripts()

    # quem lê o token do endereço é o acesso: ele o tira de lá antes de mandar
    assert "history.replaceState" in scripts["access.js"]
    access = scripts["access.js"]
    take = function_body(access, access.index("function takeTokenFromAddress"))
    assert take.index("replaceUrl(") < take.index("sendToken(")
    for name, text in scripts.items():
        for word in ["history.state", "history.pushState", "location.assign", "location.replace("]:
            assert word not in text, f"{word} em {name}"
        assert not re.search(r"location\.(hash|href|search)\s*=[^=]", text), name
    for name in ("terminal.js", "terminals.js", "terminal-socket.js", "terminal-link.js"):
        assert "localStorage" not in scripts[name], name
    assert "localStorage" not in access


def test_the_title_is_set_with_text_only():
    script = read_web_file("terminal.js")

    assert "document.title = windowTitle(" in script
    assert "innerHTML" not in script


def test_the_terminal_page_has_embed_and_fullscreen_rules():
    css = read_web_file("terminal.css")

    assert re.search(r'(?m)^body\[data-mode="embed"\]\s*\{', css)
    full = re.search(r'(?m)^body\[data-mode="full"\]\s*\{([^}]*)\}', css)
    assert full
    assert re.search(r"height:\s*100d?vh", full.group(1))
    assert "max-width" not in css


def test_the_fullscreen_tab_lets_go_of_its_opener_on_load_and_on_every_fragment_change():
    script = read_web_file("terminal.js")

    assert script.count("window.opener = null") == 1
    assert 'document.body.dataset.mode === "full"' in script
    handler = script[script.index('window.addEventListener("hashchange"') :]
    assert handler.split("});")[0].count("forgetOpener()") == 1
    assert script.count("forgetOpener();") == 2


NO_SESSION_TEXT = (
    "Este projeto não tem sessão do tmux. Para abrir uma, abra um terminal na pasta do projeto "
    "e rode: tmux new-session -s nome-da-sessão"
)
TMUX_OLD_TEXT = "A visualização precisa do tmux 3.2 ou mais novo."


def test_the_no_session_texts_are_in_the_script_and_show_no_path():
    script = read_web_file("terminals.js")

    assert NO_SESSION_TEXT in script
    assert TMUX_OLD_TEXT in script
    for text in (NO_SESSION_TEXT, TMUX_OLD_TEXT):
        assert not re.search(r"[~\\]|[A-Za-z]:\\|/", text)


def test_the_terminal_message_is_a_status_region():
    page = read_web_file("index.html")

    tag = re.search(r'<p id="terminal-message"[^>]*>', page)
    assert tag
    assert 'role="status"' in tag.group(0)
    assert re.search(r"\bhidden\b", tag.group(0))


def css_rule(css, selector):
    match = re.search(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert match, f"sem a regra {selector}"
    return match.group(1)


def test_the_panel_is_marked_when_the_connection_to_the_server_is_lost():
    rule = css_rule(read_web_file("screen.css"), 'body[data-connection="lost"] #terminal-panel')

    assert "dashed" in rule
    for color in FOUR_STATE_COLORS:
        assert color not in rule


def test_the_terminal_marks_stale_and_ended_differently_from_each_other_and_from_live():
    css = read_web_file("terminal.css")
    stale = css_rule(css, 'body[data-state="stale"] #terminal-state')
    ended = css_rule(css, 'body[data-state="ended"] #terminal-state')

    assert "dashed" in stale
    assert "double" in ended
    assert stale != ended
    # ao vivo não tem regra própria: é a aparência de base, sem tracejado nem tarja
    assert 'body[data-state="live"]' not in css
    assert "dashed" not in css_rule(css, "#terminal-state")
    for color in FOUR_STATE_COLORS:
        assert color not in stale + ended


def test_the_terminal_page_has_the_state_and_the_connection_banner():
    page = read_web_file("terminal.html")

    assert re.search(r'<span id="terminal-state" role="status">', page)
    assert re.search(r'<p id="connection-banner" role="alert" hidden>', page)


def test_the_terminal_page_reacts_to_a_drop_a_refusal_and_a_refused_access():
    script = read_web_file("terminal.js")

    assert "onAccessRefused" in script
    assert "onTokenRejected" not in script
    assert "onRefused" in script
    assert "banner.hidden" in script
    assert "terminal.reset()" in script and "terminal.resize(columns, rows)" in script


def test_every_session_button_says_it_is_out_of_date_when_the_connection_is_lost():
    css = read_web_file("screen.css")

    rule = css_rule(
        css,
        'body[data-connection="lost"] #session-buttons button:not([data-state="ended"])::after',
    )
    assert 'content: ", desatualizada"' in rule


def test_a_session_that_is_not_found_gets_its_own_message_in_portuguese():
    script = read_web_file("terminal.js")
    texts = read_web_file("terminals.js")

    assert "4404: MESSAGES.sessionGone" in script
    assert "4403: MESSAGES.disabled" in script
    assert "Esta sessão do tmux não foi encontrada." in texts


def test_the_keyboard_script_keeps_nothing():
    script = read_web_file("terminal-keyboard.js")

    for word in [
        "localStorage",
        "sessionStorage",
        "document.cookie",
        "history.",
        "console.",
        "innerHTML",
        "location",
        "JSON.stringify",
    ]:
        assert word not in script, word
    # nenhuma variável do módulo guarda o que se digita: no nível do arquivo só há constantes
    assert not re.findall(r"^(?:let|var)\b", script, re.MULTILINE)


def test_the_keyboard_notices_are_the_exact_portuguese_texts():
    script = read_web_file("terminal-keyboard.js")

    assert "Texto grande demais para colar (mais de 20.000 caracteres). Nada foi enviado." in script
    assert "Não foi possível enviar o que você digitou à sessão. Nada foi reenviado." in script


# o acesso é um cookie que o navegador manda sozinho: nenhum script leva o token num pedido ou num
# endereço
def test_only_the_access_script_enters_and_talks_to_the_other_tabs():
    scripts = own_scripts()

    for name, text in scripts.items():
        if name != "access.js":
            assert "/terminals/login" not in text, name
            assert "/terminals/logout" not in text, name
        assert "Authorization" not in text, name
        assert "Bearer" not in text, name
    for name in ("terminals.js", "terminal.js", "main.js"):
        assert not re.search(r"token[:=]", scripts[name]), name
    link = scripts["terminal-link.js"]
    assert "token" not in function_body(link, link.index("export function buildLink"))
    assert "token" not in function_body(link, link.index("export function openFullscreen"))
    assert "new BroadcastChannel(ACCESS_CHANNEL)" in scripts["access.js"]
