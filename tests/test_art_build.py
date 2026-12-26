import importlib.util
from pathlib import Path

import pytest
from png_reader import chunk_names, read_png

ART_DIR = Path(__file__).parent.parent / "art"


def load_build_module():
    # a pasta art/ não é um pacote: carrega o script pelo caminho
    spec = importlib.util.spec_from_file_location("art_build", ART_DIR / "build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build = load_build_module()

PALETTE_TEXT = """# cores de teste
r #ff0000
g #00ff00

b #0000ff
"""


@pytest.fixture
def palette_file(tmp_path):
    path = tmp_path / "palette.txt"
    path.write_text(PALETTE_TEXT)
    return path


@pytest.fixture
def art_dir(tmp_path, palette_file):
    directory = tmp_path / "art"
    directory.mkdir()
    palette_file.rename(directory / "palette.txt")
    (directory / "one.txt").write_text("r.g\n.b.\n")
    (directory / "ground.txt").write_text("rg\n")
    return directory


def test_palette_maps_each_letter_to_its_color_and_the_dot_to_transparent(palette_file):
    palette = build.load_palette(palette_file)

    assert palette == {
        ".": (0, 0, 0, 0),
        "r": (255, 0, 0, 255),
        "g": (0, 255, 0, 255),
        "b": (0, 0, 255, 255),
    }


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (". #ffffff\n", "reservad"),
        ("r #ff0000\nr #00ff00\n", "repetid"),
        ("r ff0000\n", "cor"),
        ("r #ff00\n", "cor"),
        ("rr #ff0000\n", "letra"),
        ("r\n", "formato"),
    ],
)
def test_palette_refuses_bad_lines_and_says_where(tmp_path, text, message):
    path = tmp_path / "palette.txt"
    path.write_text(text)

    with pytest.raises(ValueError, match=message) as error:
        build.load_palette(path)

    assert "palette.txt:" in str(error.value)


def test_palette_refuses_more_than_24_colors(tmp_path):
    letters = "abcdefghijklmnopqrstuvwxy"
    path = tmp_path / "palette.txt"
    path.write_text("".join(f"{letter} #0000{index:02x}\n" for index, letter in enumerate(letters)))

    with pytest.raises(ValueError, match="24"):
        build.load_palette(path)


def test_grid_turns_text_into_rows_of_colors(tmp_path, palette_file):
    palette = build.load_palette(palette_file)
    path = tmp_path / "one.txt"
    path.write_text("r.g\n.b.\n")

    rows = build.load_grid(path, palette)

    assert rows == [
        [(255, 0, 0, 255), (0, 0, 0, 0), (0, 255, 0, 255)],
        [(0, 0, 0, 0), (0, 0, 255, 255), (0, 0, 0, 0)],
    ]


@pytest.mark.parametrize(
    ("text", "message", "line"),
    [
        ("r.g\n.b\n", "largura", 2),
        ("r.x\n", "letra", 1),
        ("", "vazia", None),
        ("r.g\n\n.b.\n", "largura", 2),
    ],
)
def test_grid_refuses_bad_input_and_says_where(tmp_path, palette_file, text, message, line):
    palette = build.load_palette(palette_file)
    path = tmp_path / "bad.txt"
    path.write_text(text)

    with pytest.raises(ValueError, match=message) as error:
        build.load_grid(path, palette)

    expected = "bad.txt" if line is None else f"bad.txt:{line}"
    assert expected in str(error.value)


def test_png_has_only_the_three_basic_chunks_and_reads_back_the_same():
    rows = [[(1, 2, 3, 255), (0, 0, 0, 0)], [(9, 8, 7, 255), (5, 5, 5, 255)]]

    data = build.encode_png(rows)

    assert chunk_names(data) == ["IHDR", "IDAT", "IEND"]
    assert read_png(data) == (2, 2, rows)


def test_encoding_twice_gives_identical_bytes():
    rows = [[(1, 2, 3, 255)] * 4] * 3

    assert build.encode_png(rows) == build.encode_png(rows)


def test_render_all_makes_one_png_per_grid_and_skips_the_palette(art_dir):
    rendered = build.render_all(art_dir)

    assert sorted(rendered) == ["ground.png", "one.png"]
    assert read_png(rendered["one.png"])[:2] == (3, 2)


def test_build_all_writes_the_pngs_and_creates_the_folder(art_dir, tmp_path):
    out_dir = tmp_path / "out" / "img"

    build.build_all(art_dir, out_dir)

    assert sorted(path.name for path in out_dir.iterdir()) == ["ground.png", "one.png"]
    assert read_png((out_dir / "one.png").read_bytes())[:2] == (3, 2)


def test_check_passes_when_the_pngs_match_the_grids(art_dir, tmp_path, capsys):
    out_dir = tmp_path / "img"
    build.build_all(art_dir, out_dir)

    code = build.main(["--check"], art_dir=art_dir, out_dir=out_dir)

    assert code == 0
    assert "iguais" in capsys.readouterr().out


def test_check_fails_and_names_the_png_that_differs_or_is_missing(art_dir, tmp_path, capsys):
    out_dir = tmp_path / "img"
    build.build_all(art_dir, out_dir)
    (out_dir / "one.png").write_bytes(b"outra coisa")
    (out_dir / "ground.png").unlink()

    code = build.main(["--check"], art_dir=art_dir, out_dir=out_dir)

    output = capsys.readouterr().out
    assert code == 1
    assert "one.png" in output
    assert "ground.png" in output


def test_check_ignores_a_png_that_has_no_grid(art_dir, tmp_path):
    out_dir = tmp_path / "img"
    build.build_all(art_dir, out_dir)
    (out_dir / "retocado-a-mao.png").write_bytes(b"feito no piskel")

    assert build.main(["--check"], art_dir=art_dir, out_dir=out_dir) == 0


def test_without_options_main_writes_into_the_output_folder(art_dir, tmp_path):
    out_dir = tmp_path / "img"

    code = build.main([], art_dir=art_dir, out_dir=out_dir)

    assert code == 0
    assert (out_dir / "one.png").exists()


def test_preview_enlarges_8_times_and_repeats_ground_and_skyline_3_times(art_dir, tmp_path):
    preview_dir = tmp_path / "preview"

    code = build.main(
        ["--preview", str(preview_dir)], art_dir=art_dir, out_dir=tmp_path / "nao-usado"
    )

    assert code == 0
    assert read_png((preview_dir / "one.png").read_bytes())[:2] == (3 * 8, 2 * 8)
    assert read_png((preview_dir / "ground.png").read_bytes())[:2] == (2 * 3 * 8, 1 * 8)
    assert not (tmp_path / "nao-usado").exists()


def test_main_reports_a_bad_grid_and_exits_with_2(art_dir, tmp_path, capsys):
    (art_dir / "one.txt").write_text("rz\n")

    code = build.main([], art_dir=art_dir, out_dir=tmp_path / "img")

    assert code == 2
    assert "one.txt:1" in capsys.readouterr().out


def test_every_grid_has_its_png_and_the_png_is_the_one_the_grid_builds():
    web_img = ART_DIR.parent / "src" / "cidadolandia" / "web" / "img"

    for name, data in build.render_all(ART_DIR).items():
        target = web_img / name
        assert target.exists(), f"falta o PNG de {name}"
        assert target.read_bytes() == data, f"{name} difere do gerado pela grade"
