"""Which packages the graph draws, and where. Plain maths, so it is tested without a browser.

The package is top left. Each column to the right is one step further from it.
"""
from dataclasses import dataclass
from math import atan2, degrees, hypot

from src import config

WIDTH, HEIGHT = 132, 30  # one box, in pixels. package.css uses the same numbers.
COLUMN_GAP, ROW_GAP = 46, 10


@dataclass
class Box:
    name: str
    column: int  # 0 is the package itself
    x: int
    y: int


@dataclass
class Line:
    x: int
    y: int
    length: float
    angle: float  # in degrees, clockwise from pointing right


@dataclass
class Layout:
    boxes: list
    lines: list
    width: int
    height: int
    total: int  # packages that could be drawn, without the one in the middle


def place(root, chosen, key):
    """A Box for the package and for each chosen node, one column per step."""
    boxes, filled = [Box(root, 0, 0, 0)], {}
    for node in chosen:
        column = node[key]
        row = filled.get(column, 0)
        filled[column] = row + 1
        boxes.append(Box(node["name"], column, column * (WIDTH + COLUMN_GAP),
                         row * (HEIGHT + ROW_GAP)))
    return boxes


def join(left, right):
    """A line from the middle of one box's right side to the next box's left side."""
    x, y = left.x + WIDTH, left.y + HEIGHT // 2
    across, down = right.x - x, right.y + HEIGHT // 2 - y
    return Line(x, y, round(hypot(across, down), 1), round(degrees(atan2(down, across)), 2))


def lines_between(boxes, links):
    """Only neighbouring columns are joined, each pair once, so the drawing stays readable."""
    by_name = {box.name: box for box in boxes}
    pairs = set()
    for link in links:
        ends = [by_name.get(link["from"]), by_name.get(link["to"])]
        if None not in ends and abs(ends[0].column - ends[1].column) == 1:
            left, right = sorted(ends, key=lambda box: box.column)
            pairs.add((left.name, right.name))
    return [join(by_name[a], by_name[b]) for a, b in sorted(pairs)]


def build(root, nodes, links, key, max_level=None, limit=config.GRAPH_DRAW_LIMIT):
    """`key` is what says how far a node is: "level" or "distance". The nearest are kept."""
    wanted = [node for node in nodes
              if node[key] > 0 and (max_level is None or node[key] <= max_level)]
    wanted.sort(key=lambda node: (node[key], node["name"]))
    boxes = place(root, wanted[:limit], key)
    width = max(box.x for box in boxes) + WIDTH
    height = max(box.y for box in boxes) + HEIGHT
    return Layout(boxes, lines_between(boxes, links), width, height, len(wanted))
