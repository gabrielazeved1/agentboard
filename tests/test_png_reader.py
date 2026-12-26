import struct
import zlib

import pytest
from png_reader import chunk_names, read_png

SIGNATURE = b"\x89PNG\r\n\x1a\n"
RGBA = 6
RGB = 2
PALETTE = 3


def chunk(name, payload):
    body = name + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body))


def make_png(width, height, color_type, raw, *, depth=8, interlace=0, before_data=()):
    header = struct.pack(">IIBBBBB", width, height, depth, color_type, 0, 0, interlace)
    chunks = [chunk(b"IHDR", header), *before_data]
    chunks += [chunk(b"IDAT", zlib.compress(raw)), chunk(b"IEND", b"")]
    return SIGNATURE + b"".join(chunks)


def paeth(left, up, up_left):
    estimate = left + up - up_left
    distances = [abs(estimate - left), abs(estimate - up), abs(estimate - up_left)]
    return [left, up, up_left][distances.index(min(distances))]


def filtered_row(kind, row, previous, bytes_per_pixel):
    out = bytearray([kind])
    for index, value in enumerate(row):
        left = row[index - bytes_per_pixel] if index >= bytes_per_pixel else 0
        up = previous[index]
        up_left = previous[index - bytes_per_pixel] if index >= bytes_per_pixel else 0
        predictor = [0, left, up, (left + up) // 2, paeth(left, up, up_left)][kind]
        out.append((value - predictor) % 256)
    return bytes(out)


def test_reads_rgba_pixels_row_by_row():
    raw = b"\x00" + bytes([10, 20, 30, 255, 40, 50, 60, 0]) + b"\x00" + bytes([1, 2, 3, 4] * 2)

    width, height, rows = read_png(make_png(2, 2, RGBA, raw))

    assert (width, height) == (2, 2)
    assert rows == [
        [(10, 20, 30, 255), (40, 50, 60, 0)],
        [(1, 2, 3, 4), (1, 2, 3, 4)],
    ]


def test_reads_rgb_pixels_as_fully_opaque():
    raw = b"\x00" + bytes([10, 20, 30, 40, 50, 60])

    _, _, rows = read_png(make_png(2, 1, RGB, raw))

    assert rows == [[(10, 20, 30, 255), (40, 50, 60, 255)]]


def test_reads_palette_pixels_with_and_without_transparency():
    palette = chunk(b"PLTE", bytes([1, 1, 1, 2, 2, 2, 3, 3, 3]))
    transparency = chunk(b"tRNS", bytes([0, 128]))
    raw = b"\x00" + bytes([0, 1, 2])

    _, _, with_alpha = read_png(make_png(3, 1, PALETTE, raw, before_data=[palette, transparency]))
    _, _, without_alpha = read_png(make_png(3, 1, PALETTE, raw, before_data=[palette]))

    assert with_alpha == [[(1, 1, 1, 0), (2, 2, 2, 128), (3, 3, 3, 255)]]
    assert without_alpha == [[(1, 1, 1, 255), (2, 2, 2, 255), (3, 3, 3, 255)]]


@pytest.mark.parametrize("kind", [0, 1, 2, 3, 4])
def test_undoes_every_row_filter(kind):
    pixels = [
        [7, 200, 13, 255, 90, 91, 92, 128, 250, 3, 4, 5],
        [8, 100, 14, 255, 95, 96, 97, 128, 1, 2, 3, 4],
        [9, 150, 15, 255, 0, 255, 0, 255, 100, 100, 100, 100],
    ]
    previous = [0] * 12
    raw = b""
    for row in pixels:
        raw += filtered_row(kind, row, previous, 4)
        previous = row

    _, _, rows = read_png(make_png(3, 3, RGBA, raw))

    expected = [[tuple(row[i : i + 4]) for i in range(0, 12, 4)] for row in pixels]
    assert rows == expected


def test_rejects_data_that_is_not_a_png():
    with pytest.raises(ValueError, match="assinatura"):
        read_png(b"GIF89a" + b"\x00" * 30)


def test_rejects_interlaced_images():
    raw = b"\x00" + bytes([0, 0, 0, 255])

    with pytest.raises(ValueError, match="entrela"):
        read_png(make_png(1, 1, RGBA, raw, interlace=1))


def test_rejects_other_bit_depths():
    raw = b"\x00" + bytes([0, 0, 0, 0, 0, 0, 0, 0])

    with pytest.raises(ValueError, match="8 bits"):
        read_png(make_png(1, 1, RGBA, raw, depth=16))


def test_rejects_color_types_without_support():
    with pytest.raises(ValueError, match="tipo de cor"):
        read_png(make_png(1, 1, 0, b"\x00\x00"))


def test_rejects_truncated_data():
    data = make_png(2, 1, RGBA, b"\x00" + bytes(8))

    with pytest.raises(ValueError, match="cortad"):
        read_png(data[:-20])


def test_rejects_a_chunk_whose_checksum_is_wrong():
    data = bytearray(make_png(1, 1, RGBA, b"\x00" + bytes(4)))
    data[-20] ^= 0xFF

    with pytest.raises(ValueError, match="crc"):
        read_png(bytes(data))


def test_rejects_pixel_data_with_the_wrong_size():
    with pytest.raises(ValueError, match="tamanho"):
        read_png(make_png(2, 2, RGBA, b"\x00" + bytes(8)))


def test_lists_the_chunk_names_in_file_order():
    text = chunk(b"tEXt", b"Software\x00algum programa")

    names = chunk_names(make_png(1, 1, RGBA, b"\x00" + bytes(4), before_data=[text]))

    assert names == ["IHDR", "tEXt", "IDAT", "IEND"]
