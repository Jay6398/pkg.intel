"""Turns a graph layout into HTML: links for packages, thin turned boxes for lines.

Streamlit removes SVG drawings, so none are used. Every name is escaped.
"""
from html import escape

from src.ui import components, links


def line_html(line, kind):
    return (f'<i class="edge {kind}" style="left:{line.x}px;top:{line.y}px;'
            f'width:{line.length}px;transform:rotate({line.angle}deg)"></i>')


def box_html(box, ecosystem, kind, query, chip):
    """The full name is the tooltip, because long names are cut short."""
    name = escape(box.name)
    style = f'style="left:{box.x}px;top:{box.y}px"'
    if box.column == 0:
        return f'<span class="node root" {style} title="{name}">{name}</span>'
    address = escape(links.package_link(ecosystem, box.name, query, chip))
    return f'<a class="node {kind}" {style} href="{address}" title="{name}">{name}</a>'


def drawing(layout, ecosystem, kind, query, chip):
    """`kind` is "needs" or "needed", which sets the colour."""
    lines = "".join(line_html(line, kind) for line in layout.lines)
    boxes = "".join(box_html(box, ecosystem, kind, query, chip) for box in layout.boxes)
    return (f'<div class="graph-scroll"><div class="graph" '
            f'style="width:{layout.width}px;height:{layout.height}px">{lines}{boxes}</div></div>')


def risk_text(node):
    """Number and word together, so colour is never the only sign."""
    if node["risk_score"] is None:
        return '<b class="severity-unknown">not scored</b>'
    label = escape(node["risk_label"])
    word = components.SHORT_LABELS.get(node["risk_label"], "")
    return f'<b class="severity-{label}">{int(node["risk_score"])} {word}</b>'


def listing(nodes, key, ecosystem, query, chip):
    """Every package of the view as text, for reading and for the keyboard."""
    rows = []
    for node in sorted(nodes, key=lambda node: (node[key], node["name"])):
        address = escape(links.package_link(ecosystem, node["name"], query, chip))
        note = " · not loaded" if node["dependencies"] == "not loaded" else ""
        rows.append(f'<li><a href="{address}">{escape(node["name"])}</a>'
                    f"<span>level {node[key]}{note}</span>{risk_text(node)}</li>")
    word = "package" if len(nodes) == 1 else "packages"
    return (f'<details class="all"><summary>All {len(nodes)} {word}</summary>'
            f"<ul>{''.join(rows)}</ul></details>")
