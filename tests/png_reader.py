"""Leitor mínimo de PNG, só para os testes (evita uma dependência como o Pillow).

Lê PNG de 8 bits, sem entrelaçamento, nos tipos RGBA, RGB e paleta. Qualquer outro vira ValueError.
"""

import struct
import zlib

SIGNATURE = b"\x89PNG\r\n\x1a\n"
CHANNELS = {2: 3, 3: 1, 6: 4}


def iter_chunks(data):
    if data[: len(SIGNATURE)] != SIGNATURE:
        raise ValueError("assinatura de PNG inválida")
    position = len(SIGNATURE)
    while position < len(data):
        if position + 8 > len(data):
            raise ValueError("PNG cortado no cabeçalho de um bloco")
        length, name = struct.unpack(">I4s", data[position : position + 8])
        end = position + 8 + length + 4
        if end > len(data):
            raise ValueError(f"PNG cortado no bloco {name.decode('latin-1')}")
        payload = data[position + 8 : position + 8 + length]
        (expected_crc,) = struct.unpack(">I", data[end - 4 : end])
        if zlib.crc32(name + payload) != expected_crc:
            raise ValueError(f"crc errado no bloco {name.decode('latin-1')}")
        yield name.decode("latin-1"), payload
        position = end


def chunk_names(data):
    return [name for name, _ in iter_chunks(data)]


def paeth(left, up, up_left):
    estimate = left + up - up_left
    distances = (abs(estimate - left), abs(estimate - up), abs(estimate - up_left))
    return (left, up, up_left)[distances.index(min(distances))]


def unfilter(raw, width, height, bytes_per_pixel):
    stride = width * bytes_per_pixel
    if len(raw) != height * (stride + 1):
        raise ValueError(
            f"tamanho dos dados do PNG errado: {len(raw)} bytes, esperados {height * (stride + 1)}"
        )
    rows = []
    previous = bytearray(stride)
    for y in range(height):
        start = y * (stride + 1)
        kind = raw[start]
        row = bytearray(raw[start + 1 : start + 1 + stride])
        for x in range(stride):
            left = row[x - bytes_per_pixel] if x >= bytes_per_pixel else 0
            up = previous[x]
            up_left = previous[x - bytes_per_pixel] if x >= bytes_per_pixel else 0
            if kind == 1:
                row[x] = (row[x] + left) % 256
            elif kind == 2:
                row[x] = (row[x] + up) % 256
            elif kind == 3:
                row[x] = (row[x] + (left + up) // 2) % 256
            elif kind == 4:
                row[x] = (row[x] + paeth(left, up, up_left)) % 256
            elif kind != 0:
                raise ValueError(f"filtro de linha desconhecido: {kind}")
        rows.append(row)
        previous = row
    return rows


def read_png(data):
    """Devolve (largura, altura, linhas), cada linha uma lista de (r, g, b, a)."""
    header = None
    palette = []
    transparency = b""
    image_data = b""
    for name, payload in iter_chunks(data):
        if name == "IHDR":
            header = struct.unpack(">IIBBBBB", payload)
        elif name == "PLTE":
            palette = [tuple(payload[i : i + 3]) for i in range(0, len(payload), 3)]
        elif name == "tRNS":
            transparency = payload
        elif name == "IDAT":
            image_data += payload
    if header is None:
        raise ValueError("PNG sem bloco IHDR")
    width, height, depth, color_type, _, _, interlace = header
    if interlace != 0:
        raise ValueError("PNG com entrelaçamento não é suportado")
    if depth != 8:
        raise ValueError(f"só PNG de 8 bits é suportado, este tem {depth}")
    if color_type not in CHANNELS:
        raise ValueError(f"tipo de cor {color_type} não é suportado")

    channels = CHANNELS[color_type]
    rows = unfilter(zlib.decompress(image_data), width, height, channels)
    pixels = []
    for row in rows:
        line = []
        for x in range(width):
            values = tuple(row[x * channels : (x + 1) * channels])
            if color_type == 6:
                line.append(values)
            elif color_type == 2:
                line.append((*values, 255))
            else:
                red, green, blue = palette[values[0]]
                alpha = transparency[values[0]] if values[0] < len(transparency) else 255
                line.append((red, green, blue, alpha))
        pixels.append(line)
    return width, height, pixels
