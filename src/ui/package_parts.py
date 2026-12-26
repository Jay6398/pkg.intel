"""HTML for the package page. Plain functions: values in, text out, everything escaped."""
from html import escape

from src.ui import components, links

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
    """A number is shown large and its unit small, as in "28 MB". Zero is highlighted."""
    number, _, unit = value.partition(" ")
    if number[:1].isdigit() or number.startswith("<"):
        shown = escape(number) + (f"<small> {escape(unit)}</small>" if unit else "")
    else:
        shown = escape(value)  # words such as "size unknown" stay together
    zero = ' class="zero"' if value == "0" else ""
    return f'<div class="tile"><span class="label">{label}</span><b{zero}>{shown}</b></div>'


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
    """A longer bar means more of this part's points are added.

    Half or more turns amber. So does any open vulnerability, which must never look healthy.
    """
    points, most = reason["points"], reason["max"]
    share = 0 if not points else min(round(points * 100 / most), 100)
    shown = "?" if points is None else f"+{points}"
    serious = share >= 50 or (reason["part"] == "vulnerabilities" and share > 0)
    colour = "heavy" if serious else "light"
    return (f'<li><div><span>{escape(PART_NAMES.get(reason["part"], reason["part"]))}</span>'
            f"<b>{shown}</b></div>"
            f'<div class="track"><i class="{colour}" style="width:{share}%"></i></div>'
            f'<small>{escape(reason["text"])}</small></li>')


def score_card(reasons):
    body = "".join(bar(reason) for reason in reasons) or "<li>Not scored yet.</li>"
    return f'<div class="panel score"><h2>Why this score</h2><ul>{body}</ul></div>'


def vulnerability_row(item):
    fixed = item["fixed_version"]
    fix = f"fixed in {fixed}" if fixed else "no fixed version yet"
    severity = escape(item["severity"])
    return (f'<li><code>{escape(item["id"])}</code><b class="severity-{severity}">{severity}</b>'
            f"<span>{escape(fix)}</span></li>")


def vulnerability_card(details):
    if not details["vulnerabilities_checked"]:
        body = "<p>Not checked for this version yet.</p>"
    elif not details["vulnerabilities"]:
        body = "<p>No known vulnerabilities.</p>"
    else:
        body = f'<ul>{"".join(map(vulnerability_row, details["vulnerabilities"]))}</ul>'
    return f'<div class="panel vulnerabilities"><h2>Known vulnerabilities</h2>{body}</div>'


def maintainer_card(people):
    chips = "".join(
        f'<span class="chip">{escape(person["name"])}'
        f'{" (organisation)" if person["organisation"] else ""}</span>'
        for person in people)
    body = f'<div class="chips">{chips}</div>' if people else "<p>No maintainers published.</p>"
    return f'<div class="panel"><h2>Maintainers</h2>{body}</div>'


def similar_card(item, ecosystem, query, chip):
    """Risk as number, word and colour. The mockup shows the number alone, which is not enough."""
    address = escape(links.package_link(ecosystem, item["name"], query, chip))
    score, label = item["risk_score"], escape(item["risk_label"])
    if score is None:
        risk = '<span class="severity-unknown"><small>NOT SCORED</small></span>'
    else:
        word = components.SHORT_LABELS.get(item["risk_label"], "")
        risk = f'<span class="severity-{label}"><b>{int(score)}</b><small>{word}</small></span>'
    count = components.deps_text(item["direct_dependency_count"])
    facts = f'{components.size_text(item["size_mb"])} · {count}'
    return (f'<a class="similar-card" href="{address}"><span><strong>{escape(item["name"])}</strong>'
            f"<em>{escape(facts)}</em></span>{risk}</a>")


def similar_row(found, ecosystem, query, chip):
    cards = "".join(similar_card(item, ecosystem, query, chip) for item in found)
    body = f'<div class="similar">{cards}</div>' if found else \
        '<p class="none">No similar package found.</p>'
    return f'<div class="similar-row"><h2>Similar, but different</h2>{body}</div>'
