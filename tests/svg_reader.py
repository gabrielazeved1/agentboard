import math
import re
from html.parser import HTMLParser

SUPPORTED_ELEMENTS = {"circle", "rect", "line", "path"}
PATH_TOKEN = re.compile(r"([A-Za-z])|(-?\d+(?:\.\d+)?)")


class SymbolCollector(HTMLParser):
    """Guarda os elementos de desenho de um <symbol>, sem biblioteca de svg."""

    def __init__(self, symbol_id):
        super().__init__()
        self.symbol_id = symbol_id
        self.inside = False
        self.found = False
        self.view_size = 16.0
        self.shapes = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "symbol" and values.get("id") == self.symbol_id:
            self.inside = True
            self.found = True
            view_box = values.get("viewbox")
            if view_box:
                self.view_size = float(view_box.split()[2])
        elif self.inside:
            if tag not in SUPPORTED_ELEMENTS:
                raise ValueError(f"elemento sem suporte em {self.symbol_id}: {tag}")
            self.shapes.append((tag, values))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == "symbol":
            self.inside = False


def parse_polygons(path_data, symbol_id):
    """Lê só M, L, H, V e Z absolutos. Qualquer outro comando é recusado."""
    polygons = []
    current = []
    command = None
    numbers = []
    x = y = 0.0

    def flush_polygon():
        nonlocal current
        if len(current) >= 3:
            polygons.append(current)
        current = []

    def apply(command, numbers):
        nonlocal x, y
        if command in "ML":
            x, y = numbers
            current.append((x, y))
        elif command == "H":
            x = numbers[0]
            current.append((x, y))
        elif command == "V":
            y = numbers[0]
            current.append((x, y))

    arity = {"M": 2, "L": 2, "H": 1, "V": 1, "Z": 0}
    for letter, number in PATH_TOKEN.findall(path_data):
        if letter:
            if letter.upper() != letter or letter not in arity:
                raise ValueError(f"comando de caminho sem suporte em {symbol_id}: {letter}")
            if letter == "Z":
                flush_polygon()
                command = None
                continue
            if letter == "M":
                flush_polygon()
            command = letter
            numbers = []
        else:
            numbers.append(float(number))
            if len(numbers) == arity[command]:
                apply(command, numbers)
                numbers = []
                if command == "M":
                    command = "L"
    flush_polygon()
    return polygons


def winding_and_crossings(point, polygons):
    px, py = point
    winding = 0
    crossings = 0
    for polygon in polygons:
        for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1], strict=True):
            if (y1 <= py) != (y2 <= py):
                x_at = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
                if x_at > px:
                    crossings += 1
                    winding += 1 if y2 > y1 else -1
    return winding, crossings


def distance_to_segment(point, start, end):
    px, py = point
    (x1, y1), (x2, y2) = start, end
    length_squared = (x2 - x1) ** 2 + (y2 - y1) ** 2
    if length_squared == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * (x2 - x1) + (py - y1) * (y2 - y1)) / length_squared))
    return math.hypot(px - (x1 + t * (x2 - x1)), py - (y1 + t * (y2 - y1)))


def shape_covers(tag, values, point, symbol_id):
    if tag == "rect":
        x, y = float(values["x"]), float(values["y"])
        width, height = float(values["width"]), float(values["height"])
        return x <= point[0] <= x + width and y <= point[1] <= y + height
    if tag == "circle":
        distance = math.hypot(point[0] - float(values["cx"]), point[1] - float(values["cy"]))
        radius = float(values["r"])
        if values.get("fill") == "none":
            return abs(distance - radius) <= float(values.get("stroke-width", 1)) / 2
        return distance <= radius
    if tag == "line":
        start = (float(values["x1"]), float(values["y1"]))
        end = (float(values["x2"]), float(values["y2"]))
        return distance_to_segment(point, start, end) <= float(values.get("stroke-width", 1)) / 2
    polygons = parse_polygons(values["d"], symbol_id)
    winding, crossings = winding_and_crossings(point, polygons)
    if values.get("fill-rule") == "evenodd":
        return crossings % 2 == 1
    return winding != 0


def rasterize_symbol(html_text, symbol_id, size=16):
    """Desenha o <symbol> numa grade de size x size, olhando o centro de cada célula."""
    collector = SymbolCollector(symbol_id)
    collector.feed(html_text)
    if not collector.found:
        raise ValueError(f"símbolo não encontrado: {symbol_id}")
    scale = collector.view_size / size
    grid = []
    for row in range(size):
        cells = []
        for column in range(size):
            point = ((column + 0.5) * scale, (row + 0.5) * scale)
            cells.append(
                any(shape_covers(tag, values, point, symbol_id) for tag, values in collector.shapes)
            )
        grid.append(cells)
    return grid


def silhouette_difference(first, second):
    """Fração das células em que as duas grades não concordam."""
    cells = [
        (a, b)
        for row_a, row_b in zip(first, second, strict=True)
        for a, b in zip(row_a, row_b, strict=True)
    ]
    return sum(a != b for a, b in cells) / len(cells)
