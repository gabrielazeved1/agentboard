import re
from pathlib import Path

WEB_DIR = Path(__file__).parent.parent / "src" / "cidadolandia" / "web"

FOUR_STATE_COLORS = ["#1d4ed8", "#f59e0b", "#15803d", "#4b5563"]
STATES_WITH_ART = ["working", "waiting", "stopped", "no_signal", "unknown"]


SCRIPTS = ["state.js", "watcher.js", "main.js"]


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
    assert '<ul id="city"' in html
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


def test_each_state_with_art_points_to_its_own_image_that_exists():
    for state in STATES_WITH_ART:
        rule = css_rule_for(f'[data-state="{state}"] .art-state')

        assert f'background-image: url("img/{state}.png")' in rule, state
        assert (WEB_DIR / "img" / f"{state}.png").is_file(), state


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


def test_the_five_states_use_five_different_images():
    images = []
    for state in STATES_WITH_ART:
        rule = css_rule_for(f'[data-state="{state}"] .art-state')
        images.append(re.search(r'url\("(img/[a-z_]+\.png)"\)', rule).group(1))

    assert len(set(images)) == len(STATES_WITH_ART), images


def test_a_stale_plate_has_its_own_look_apart_from_the_four_states():
    rule = css_rule_for('[data-connection="lost"] .plate')

    assert "#e5e7eb" in rule
    assert "dashed" in rule
    for color in FOUR_STATE_COLORS:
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
    for path in web_text_files():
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


def test_the_city_is_a_wrapping_grid_of_buildings():
    rule = css_rule_for("#city")

    assert "display: grid" in rule
    assert "auto-fill" in rule


def test_each_lot_stands_on_a_repeating_sidewalk_and_the_sky_has_a_repeating_skyline():
    lot = css_rule_for(".lot")
    body = css_rule_for("body")

    assert 'url("img/ground.png")' in lot
    assert "repeat-x" in lot
    assert 'url("img/skyline.png")' in body
    assert "repeat-x" in body


def test_the_art_is_shown_at_whole_multiples_of_its_pixels_without_blurring():
    rule = css_rule_for(".art")

    assert "width: 144px" in rule
    assert "height: 144px" in rule
    assert "image-rendering: pixelated" in rule


def test_the_plate_is_legible_and_wraps_long_names():
    rule = css_rule_for(".plate")

    assert "background: #1f2937" in rule
    assert "color: #ffffff" in rule
    assert "overflow-wrap: anywhere" in rule
    assert "min-height" in rule
    assert contrast_ratio("#ffffff", "#1f2937") >= 7


def test_every_image_the_css_uses_is_a_local_png_that_exists():
    css = read_web_file("screen.css")

    urls = re.findall(r"url\(([^)]*)\)", css)

    assert urls, "o css não usa nenhuma imagem"
    for url in urls:
        match = re.fullmatch(r'"img/([a-z_]+\.png)"', url)
        assert match, f"url fora do padrão: {url}"
        assert (WEB_DIR / "img" / match.group(1)).is_file(), url
    assert "data:" not in css


def test_nothing_in_the_page_moves_or_makes_sound():
    css = read_web_file("screen.css")
    for word in ["@keyframes", "animation", "transition"]:
        assert word not in css, word
    for path in web_text_files():
        text = path.read_text()
        for word in ["Audio", "<audio", "<video"]:
            assert word not in text, f"{word} em {path.name}"


def test_the_main_script_builds_the_structure_of_the_contract():
    main = read_web_file("main.js")

    assert 'getElementById("city")' in main
    assert "blocks" not in main
    for piece in [
        '"building"',
        '"lot"',
        '"art art-state"',
        '"art art-stale"',
        '"plate"',
        '"building-name"',
        '"building-label"',
        '"stale-tag"',
        "aria-hidden",
    ]:
        assert piece in main, piece


def test_the_stale_art_has_its_own_image_that_exists_and_is_not_a_state_image():
    rule = css_rule_for(".art-stale")

    assert 'background-image: url("img/stale.png")' in rule
    assert (WEB_DIR / "img" / "stale.png").is_file()
    for state in STATES_WITH_ART:
        assert "stale.png" not in css_rule_for(f'[data-state="{state}"] .art-state')


def test_with_a_lost_connection_the_stale_art_replaces_the_state_art():
    assert "visibility: hidden" in css_rule_for(".art-stale")
    assert "visibility: visible" in css_rule_for('body[data-connection="lost"] .art-stale')
    assert "visibility: hidden" in css_rule_for('body[data-connection="lost"] .art-state')


def test_the_hidden_art_layer_is_never_display_none_so_the_image_is_already_loaded():
    # com o servidor fora do ar a imagem de desatualizado não poderia mais ser baixada
    css = read_web_file("screen.css")
    for selector in [".art", ".art-state", ".art-stale"]:
        assert "display: none" not in css_rule_for(selector), selector
    for match in re.finditer(r"([^{}]*\.art[^{}]*)\{([^}]*)\}", css):
        assert "display: none" not in match.group(2), match.group(1).strip()
