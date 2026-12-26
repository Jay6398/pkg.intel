import re

import pytest

from src import config
from src.ui import theme

CSS = theme.STYLES.read_text(encoding="utf-8")
MORE_CSS = theme.PACKAGE_STYLES.read_text(encoding="utf-8")  # uses the variables, defines none
# The two blocks that define the variables, found by their selectors.
BLOCKS = {
    "dark": re.search(r':root, \[data-theme="dark"\] \{(.*?)\n\}', CSS, re.S),
    "light": re.search(r':root:has\(\[data-theme="light"\]\) \{(.*?)\n\}', CSS, re.S),
}


def variables(name):
    return dict(re.findall(r"--([\w-]+):\s*(#[0-9A-Fa-f]{6})", BLOCKS[name].group(1)))


def luminance(colour):
    """How bright a colour looks, from the accessibility standard (WCAG)."""
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(one, other):
    high, low = sorted([luminance(one), luminance(other)], reverse=True)
    return (high + 0.05) / (low + 0.05)


def mix(colour, base, share):
    """A see-through tint of `colour` over `base`, as the tags use."""
    pairs = [(int(colour[i:i + 2], 16), int(base[i:i + 2], 16)) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(top * share + under * (1 - share)):02X}" for top, under in pairs)


@pytest.mark.parametrize("saved,chosen", [
    ("light", "light"), ("dark", "dark"), (None, "dark"), ("", "dark"), ("';alert(1)//", "dark")])
def test_only_light_gives_light(saved, chosen):
    assert theme.choose(saved) == chosen


def test_the_cookie_script_holds_only_a_known_word():
    assert "theme=light;" in theme.cookie_script("light")
    assert "alert" not in theme.cookie_script("';alert(1)//")


def test_both_themes_define_the_same_names():
    names = [set(re.findall(r"--([\w-]+):", BLOCKS[theme_name].group(1)))
             for theme_name in ("dark", "light")]
    assert names[0] == names[1]


@pytest.mark.parametrize("name", ["dark", "light"])
def test_text_contrast(name):
    v = variables(name)
    pairs = [(v[text], v[back]) for back in ("bg", "card")
             for text in ("text", "text-soft", "text-muted")]
    pairs += [(v[f"risk-{level}-text"], v["card"]) for level in ("low", "med", "high")]
    pairs += [(v["on-primary"], v["primary"]), (v["primary"], v["card"])]
    pairs += [(v["pypi-text"], mix(v["pypi-tint"], v["card"], 0.2)),
              (v["risk-low-text"], mix(v["risk-low"], v["card"], 0.15))]  # the npm tag
    pairs += [(v["hero-start"], v["bg"]), (v["hero-end"], v["bg"])]
    weak = [(one, other, round(contrast(one, other), 2))
            for one, other in pairs if contrast(one, other) < 4.5]
    assert not weak


def test_no_colour_is_written_outside_the_variable_blocks():
    rest = CSS + MORE_CSS
    for block in BLOCKS.values():
        rest = rest.replace(block.group(0), "")
    for path in (config.ROOT_DIR / "src" / "ui").glob("*.py"):
        rest += path.read_text(encoding="utf-8")
    assert re.findall(r"#[0-9A-Fa-f]{3,8}\b|rgba?\(", rest) == []


def test_the_tab_icon_exists():
    assert theme.FAVICON.read_bytes().startswith(b"\x89PNG")
