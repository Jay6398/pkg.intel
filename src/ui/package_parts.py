"""HTML for the package page. Plain functions: values in, text out, everything escaped."""
from html import escape

from src.ui import components

PART_NAMES = {
    "vulnerabilities": "Vulnerabilities", "maintainers": "Maintainers", "staleness": "Staleness",
    "depth": "Dependency depth", "deprecation": "Deprecation",
}
INSTALL = {"pypi": "pip install", "npm": "npm install"}
NAME_ONLY = "This package is known by name only. Its details are not loaded."
# Fixed text: nothing from a package is ever put inside the script.
COPY_SCRIPT = """<script>
if (!window.pkgCopy) {
  window.pkgCopy = true;
  document.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-text]");
    if (button) {
      navigator.clipboard.writeText(button.dataset.text).then(() => button.textContent = "Copied");
    }
  });
}
</script>"""


def heading(details):
    ecosystem = details["ecosystem"]
    version = f'<span class="version">version {escape(details["version"])}</span>' \
        if details["version"] else ""
    summary = f'<p>{escape(details["summary"] or "No summary")}</p>' if details["loaded"] else ""
    return (f'<div class="title"><h1>{escape(details["name"])}</h1>'
            f'<span class="tag tag-{escape(ecosystem)}">'
            f'{escape(components.TAGS.get(ecosystem, ecosystem))}</span>{version}{summary}</div>')


def install_box(details):
    command = escape(f'{INSTALL[details["ecosystem"]]} {details["name"]}')
    return (f'<div class="install"><span class="prompt">$</span><code>{command}</code>'
            f'<button type="button" data-text="{command}">Copy</button></div>')


def sentence(details):
    """Says no more than the score's parts do."""
    if details["risk_score"] is None:
        return "Not scored yet."
    start = f'{details["risk_label"].capitalize()} risk.'
    adding = sorted((r for r in details["risk_reasons"] if r["points"]),
                    key=lambda r: r["points"], reverse=True)
    if not adding:
        return f"{start} No risk found in the parts that could be measured."
    return " ".join([start] + [f'{r["text"]}.' for r in adding[:2]])


def tile(label, value):
    return f'<div class="tile"><span class="label">{label}</span><b>{escape(value)}</b></div>'


def tiles(details, today):
    count = details["direct_dependency_count"]
    risk_tile = (
        f'<div class="tile risk">{components.risk_ring(details["risk_score"], details["risk_label"])}'
        f"<p>{escape(sentence(details))}</p></div>")
    return ('<div class="tiles">' + risk_tile
            + tile("Install size", components.size_text(details["size_mb"]))
            + tile("Dependencies", "deps unknown" if count is None else str(count))
            + tile("Last release", components.age_text(details["last_release"], today))
            + "</div>")


def bar(reason):
    """A longer bar means more of this part's points are added. Half or more turns amber."""
    points, most = reason["points"], reason["max"]
    share = 0 if not points else min(round(points * 100 / most), 100)
    shown = "?" if points is None else f"+{points}"
    colour = "heavy" if share >= 50 else "light"
    return (f'<li><div><span>{escape(PART_NAMES.get(reason["part"], reason["part"]))}</span>'
            f"<b>{shown}</b></div>"
            f'<div class="track"><i class="{colour}" style="width:{share}%"></i></div>'
            f'<small>{escape(reason["text"])}</small></li>')


def score_card(reasons):
    body = "".join(bar(reason) for reason in reasons) or "<li>Not scored yet.</li>"
    return f'<div class="panel score"><h2>Why this score</h2><ul>{body}</ul></div>'
