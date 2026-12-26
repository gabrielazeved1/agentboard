from pathlib import Path

import pytest
from png_reader import chunk_names, read_png

IMAGES_DIR = Path(__file__).parent.parent / "src" / "cidadolandia" / "web" / "img"

# cada história acrescenta os seus arquivos aqui, sem tirar nenhum
EXPECTED_IMAGES = {
    "stopped.png": (48, 48),
    "ground.png": (48, 8),
    "skyline.png": (96, 32),
}
SCENERY = {"ground.png", "skyline.png"}
BUILDINGS = sorted(set(EXPECTED_IMAGES) - SCENERY)
METADATA_CHUNKS = {"tEXt", "zTXt", "iTXt", "eXIf", "tIME"}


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
