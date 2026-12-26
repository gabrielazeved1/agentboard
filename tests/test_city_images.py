from itertools import combinations
from pathlib import Path

import pytest
from png_reader import chunk_names, read_png

IMAGES_DIR = Path(__file__).parent.parent / "src" / "cidadolandia" / "web" / "img"

# cada história acrescenta os seus arquivos aqui, sem tirar nenhum
EXPECTED_IMAGES = {
    "working.png": (48, 48),
    "waiting.png": (48, 48),
    "stopped.png": (48, 48),
    "no_signal.png": (48, 48),
    "unknown.png": (48, 48),
    "stale.png": (48, 48),
    "ground.png": (48, 8),
    "skyline.png": (96, 32),
}
SCENERY = {"ground.png", "skyline.png"}
BUILDINGS = sorted(set(EXPECTED_IMAGES) - SCENERY)
METADATA_CHUNKS = {"tEXt", "zTXt", "iTXt", "eXIf", "tIME"}
# limites fixados antes dos desenhos (research.md, item 5): se um par não passar, muda-se o desenho,
# nunca estes números
MIN_DIFFERENT_SHARE = 0.20
MIN_LUMINANCE_STEP = 0.2


def luminance(pixel):
    red, green, blue, _ = pixel
    return (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255


def load(name):
    return read_png((IMAGES_DIR / name).read_bytes())


@pytest.mark.parametrize("name", sorted(EXPECTED_IMAGES))
def test_the_image_exists_and_has_the_exact_size(name):
    assert (IMAGES_DIR / name).is_file(), f"falta {name}"

    width, height, rows = load(name)

    assert (width, height) == EXPECTED_IMAGES[name]
    assert len(rows) == height
    assert all(len(row) == width for row in rows)


@pytest.mark.parametrize("name", sorted(EXPECTED_IMAGES))
def test_the_image_has_no_metadata_chunks(name):
    found = METADATA_CHUNKS & set(chunk_names((IMAGES_DIR / name).read_bytes()))

    assert not found, f"{name} tem blocos de metadados: {sorted(found)}"


@pytest.mark.parametrize("name", sorted(EXPECTED_IMAGES))
def test_every_pixel_is_fully_transparent_or_fully_opaque(name):
    _, _, rows = load(name)

    alphas = {pixel[3] for row in rows for pixel in row}

    assert alphas <= {0, 255}, f"{name} tem pixel meio-transparente: {sorted(alphas)}"


@pytest.mark.parametrize("name", BUILDINGS)
def test_a_building_has_at_least_three_levels_of_luminance(name):
    _, _, rows = load(name)

    levels = {round(luminance(pixel), 2) for row in rows for pixel in row if pixel[3] == 255}

    assert len(levels) >= 3, f"{name} tem só {len(levels)} níveis de luminosidade"


@pytest.mark.parametrize("name", BUILDINGS)
def test_a_building_fills_at_least_a_quarter_of_the_frame(name):
    width, height, rows = load(name)

    opaque = sum(1 for row in rows for pixel in row if pixel[3] == 255)

    assert opaque / (width * height) >= 0.25, f"{name} ocupa só {opaque / (width * height):.0%}"


def test_the_ground_has_no_gap_in_its_bottom_row():
    _, _, rows = load("ground.png")

    assert all(pixel[3] == 255 for pixel in rows[-1])


def test_there_is_no_image_outside_the_expected_list():
    present = {path.name for path in IMAGES_DIR.glob("*") if path.is_file()}

    assert present <= set(EXPECTED_IMAGES), sorted(present - set(EXPECTED_IMAGES))


def different_cells(first, second):
    """Conta as casas distintas em cinza: só um tem pixel, ou a luminosidade difere."""
    count = 0
    for row_a, row_b in zip(first, second, strict=True):
        for a, b in zip(row_a, row_b, strict=True):
            if (a[3] == 255) != (b[3] == 255):
                count += 1
            elif a[3] == 255 and abs(luminance(a) - luminance(b)) >= MIN_LUMINANCE_STEP:
                count += 1
    return count


def test_two_identical_drawings_do_not_count_as_different():
    drawing = [[(10, 20, 30, 255), (0, 0, 0, 0)]]

    assert different_cells(drawing, drawing) == 0


def test_same_silhouette_with_the_same_gray_does_not_count_as_different():
    # vermelho puro e um verde de mesma luminosidade: a cor muda, o cinza não
    red = [[(255, 0, 0, 255)]]
    same_gray = [[(0, 95, 0, 255)]]
    assert abs(luminance(red[0][0]) - luminance(same_gray[0][0])) < MIN_LUMINANCE_STEP

    assert different_cells(red, same_gray) == 0


def test_a_different_gray_or_a_different_silhouette_counts_as_different():
    dark = [[(0, 0, 0, 255), (0, 0, 0, 255)]]
    light = [[(255, 255, 255, 255), (0, 0, 0, 0)]]

    assert different_cells(dark, light) == 2


@pytest.mark.parametrize(("first", "second"), list(combinations(BUILDINGS, 2)))
def test_each_pair_of_buildings_is_told_apart_in_grayscale(first, second):
    _, _, rows_first = load(first)
    _, _, rows_second = load(second)
    total = EXPECTED_IMAGES[first][0] * EXPECTED_IMAGES[first][1]

    share = different_cells(rows_first, rows_second) / total

    assert share >= MIN_DIFFERENT_SHARE, f"{first} e {second} diferem em só {share:.0%} em cinza"
