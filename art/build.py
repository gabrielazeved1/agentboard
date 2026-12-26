"""Converte as grades de texto de art/ em PNG para a página.

Uso:
    python art/build.py                  escreve os PNG em src/cidadolandia/web/img
    python art/build.py --check          confere que os PNG do repositório batem com as grades
    python art/build.py --preview PASTA  escreve cópias ampliadas 8x, só para olhar
"""

import argparse
import re
import struct
import sys
import zlib
from pathlib import Path

ART_DIR = Path(__file__).parent
OUT_DIR = ART_DIR.parent / "src" / "cidadolandia" / "web" / "img"
PALETTE_NAME = "palette.txt"
MAX_COLORS = 24
TRANSPARENT = (0, 0, 0, 0)
# as faixas que se repetem na horizontal: o preview mostra 3 vezes para conferir a emenda
TILED = {"ground", "skyline"}
PREVIEW_SCALE = 8
PREVIEW_REPEATS = 3
SIGNATURE = b"\x89PNG\r\n\x1a\n"
COLOR = re.compile(r"#[0-9a-fA-F]{6}")


def load_palette(path):
    palette = {".": TRANSPARENT}
    for number, line in enumerate(path.read_text().splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        where = f"{path.name}:{number}"
        parts = line.split()
        if len(parts) != 2:
            raise ValueError(f"{where}: formato esperado: <letra> #rrggbb")
        letter, color = parts
        if len(letter) != 1:
            raise ValueError(f"{where}: a letra deve ter um caractere só, veio {letter!r}")
        if letter == ".":
            raise ValueError(f"{where}: o ponto é reservado para transparente")
        if letter in palette:
            raise ValueError(f"{where}: letra repetida: {letter!r}")
        if not COLOR.fullmatch(color):
            raise ValueError(f"{where}: cor fora do formato #rrggbb: {color!r}")
        palette[letter] = (int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16), 255)
    if len(palette) - 1 > MAX_COLORS:
        raise ValueError(f"{path.name}: mais de {MAX_COLORS} cores")
    return palette


def load_grid(path, palette):
    lines = path.read_text().split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if not lines:
        raise ValueError(f"grade vazia em {path.name}")
    width = len(lines[0])
    rows = []
    for number, line in enumerate(lines, start=1):
        where = f"{path.name}:{number}"
        if len(line) != width:
            raise ValueError(
                f"{where}: largura diferente da primeira linha ({len(line)}, não {width})"
            )
        row = []
        for letter in line:
            if letter not in palette:
                raise ValueError(f"{where}: letra {letter!r} fora da paleta")
            row.append(palette[letter])
        rows.append(row)
    return rows


def png_chunk(name, payload):
    body = name + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body))


def encode_png(rows):
    # só os três blocos básicos: nenhum metadado (usuário, caminho, hora) vai para o repositório
    height, width = len(rows), len(rows[0])
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    raw = b"".join(b"\x00" + bytes(value for pixel in row for value in pixel) for row in rows)
    return (
        SIGNATURE
        + png_chunk(b"IHDR", header)
        + png_chunk(b"IDAT", zlib.compress(raw, 9))
        + png_chunk(b"IEND", b"")
    )


def load_all_grids(art_dir):
    palette = load_palette(art_dir / PALETTE_NAME)
    return {
        path.stem: load_grid(path, palette)
        for path in sorted(art_dir.glob("*.txt"))
        if path.name != PALETTE_NAME
    }


def render_all(art_dir):
    return {f"{stem}.png": encode_png(rows) for stem, rows in load_all_grids(art_dir).items()}


def build_all(art_dir, out_dir):
    rendered = render_all(art_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, data in rendered.items():
        (out_dir / name).write_bytes(data)
    return sorted(rendered)


def enlarge(rows, scale, repeats):
    wide = [row * repeats for row in rows]
    return [[pixel for pixel in row for _ in range(scale)] for row in wide for _ in range(scale)]


def write_previews(art_dir, preview_dir):
    preview_dir.mkdir(parents=True, exist_ok=True)
    for stem, rows in load_all_grids(art_dir).items():
        repeats = PREVIEW_REPEATS if stem in TILED else 1
        data = encode_png(enlarge(rows, PREVIEW_SCALE, repeats))
        (preview_dir / f"{stem}.png").write_bytes(data)


def check(art_dir, out_dir):
    rendered = render_all(art_dir)
    problems = []
    for name, data in rendered.items():
        target = out_dir / name
        if not target.exists():
            problems.append(f"{name}: falta o PNG")
        elif target.read_bytes() != data:
            problems.append(f"{name}: o PNG difere do gerado pela grade")
    for problem in problems:
        print(problem)
    if not problems:
        print(f"{len(rendered)} PNGs iguais aos gerados das grades")
    return 1 if problems else 0


def main(argv=None, art_dir=ART_DIR, out_dir=OUT_DIR):
    parser = argparse.ArgumentParser(description="gera os PNG da cidade a partir das grades")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="só confere, não escreve")
    mode.add_argument("--preview", type=Path, metavar="PASTA", help="escreve cópias ampliadas")
    options = parser.parse_args(argv)
    try:
        if options.check:
            return check(art_dir, out_dir)
        if options.preview is not None:
            write_previews(art_dir, options.preview)
            return 0
        names = build_all(art_dir, out_dir)
    except ValueError as error:
        print(error)
        return 2
    print(f"{len(names)} PNGs escritos em {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
