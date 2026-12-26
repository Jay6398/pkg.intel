from src.ui import graph_html, graph_layout


def node(name, level, **changes):
    values = {"name": name, "level": level, "dependencies": "known", "risk_score": 14,
              "risk_label": "low"}
    return {**values, **changes}


def link(a, b):
    return {"from": a, "to": b}


def test_keeps_the_nearest_forty():
    nodes = [node(f"near{i:02}", 1) for i in range(39)] + [node("b", 2), node("c", 2)]
    layout = graph_layout.build("root", nodes, [], "level", limit=40)
    names = [box.name for box in layout.boxes]
    assert len(names) == 41 and "b" in names and "c" not in names  # the root and 40 others
    assert layout.total == 41


def test_boxes_do_not_overlap():
    nodes = [node(f"p{i}", 1 + i % 3) for i in range(20)]
    layout = graph_layout.build("root", nodes, [], "level")
    places = [(box.x, box.y) for box in layout.boxes]
    assert len(places) == len(set(places))
    assert layout.height >= max(y for _, y in places) + graph_layout.HEIGHT


def test_levels():
    nodes = [node("a", 1), node("b", 2), node("c", 3)]
    layout = graph_layout.build("root", nodes, [], "level", max_level=2)
    assert [box.name for box in layout.boxes] == ["root", "a", "b"]


def test_lines_join_neighbouring_columns_once():
    nodes = [node("a", 1), node("b", 1), node("c", 2)]
    links = [link("root", "a"), link("root", "b"), link("a", "b"), link("a", "c"),
             link("c", "a"), link("root", "c"), link("root", "missing")]
    layout = graph_layout.build("root", nodes, links, "level")
    assert len(layout.lines) == 3  # root-a, root-b, a-c; the loop back counts once
    assert all(line.length > 0 for line in layout.lines)


def test_nodes_are_links_that_keep_the_search():
    layout = graph_layout.build("root", [node("a", 1)], [link("root", "a")], "level")
    html = graph_html.drawing(layout, "pypi", "needs", "http", "npm")
    assert 'href="?package=pypi%2Fa&amp;q=http&amp;ecosystem=npm"' in html
    assert 'class="edge needs"' in html and 'class="node root"' in html


def test_the_list_holds_every_package():
    nodes = [node(f"p{i}", 1) for i in range(60)]
    html = graph_html.listing(nodes, "level", "pypi", "", None)
    assert "All 60 packages" in html and html.count("<li>") == 60
    assert "14 LOW" in html


def test_markup_in_a_name_is_shown_as_text():
    bad = '"><img src=x>'
    nodes = [node(bad, 1)]
    layout = graph_layout.build(bad, nodes, [], "level")
    html = graph_html.drawing(layout, "pypi", "needs", "", None)
    assert "<img" not in html + graph_html.listing(nodes, "level", "pypi", "", None)
