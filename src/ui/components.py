"""Builds the page's HTML. Plain functions: values in, text out.

Everything that comes from the API goes through escape(), so it is shown as text and never run.
"""
from base64 import b64encode
from datetime import date
from html import escape

from src.risk.parts import DAYS_PER_MONTH  # so cards and risk reasons agree
from src.ui import links

SHORT_LABELS = {"low": "LOW", "medium": "MED", "high": "HIGH"}
TAGS = {"pypi": "PyPI", "npm": "npm"}


def synced_text(updated):
    """`updated` is a date such as "2026-12-26", or None."""
    if updated is None:
        return "last update unknown"
    day = date.fromisoformat(updated)
    return f"synced {day.day} {day:%b %Y}"


def header(logo, updated):
    """The logo file is put into the page as text, so the browser needs no file address."""
    picture = b64encode(logo.read_bytes()).decode()
    return (f'<div class="top"><img src="data:image/svg+xml;base64,{picture}" alt="pkg.intel">'
            f'<span class="synced{"" if updated else " unknown"}">{synced_text(updated)}</span></div>')


def back_button(address):
    return f'<a class="back" href="{escape(address)}">← Back to results</a>'


def hero():
    return (
        '<div class="hero"><span class="pill">PyPI + npm</span>'
        '<h1 class="headline">Find the package that’s<span>lighter, safer, smarter.</span></h1>'
        "<p>Describe what you need in plain words. We’ll show each match’s size, "
        "dependencies and risk.</p></div>"
    )


def message(text):
    return f'<div class="note" role="status">{escape(text)}</div>'


def match_count(count):
    word = "match" if count == 1 else "matches"
    return f'<div class="count"><span>{count} {word}</span><span>sorted by relevance</span></div>'


def size_text(mb):
    if mb is None:
        return "size unknown"
    if mb >= 10:
        return f"{mb:.0f} MB"
    return f"{mb:.1f} MB" if mb >= 0.1 else "<0.1 MB"


def deps_text(count):
    if count is None:
        return "deps unknown"
    return f"{count} dep" if count == 1 else f"{count} deps"


def age_text(released, today):
    """`released` is a date such as "2026-12-01", or None."""
    if released is None:
        return "release unknown"
    days = (today - date.fromisoformat(released)).days
    if days < 1:
        return "today"
    if days < 7:
        return f"{days}d ago"
    months = int(days / DAYS_PER_MONTH)
    if not months:
        return f"{days // 7}w ago"
    return f"{months}mo ago" if months < 12 else f"{months // 12}y ago"


def risk_ring(score, label):
    """Number, word and colour together, so colour is never the only sign."""
    if score is None:
        return '<div class="ring risk-none" style="--arc:0%"><div><small>NOT SCORED</small></div></div>'
    return (f'<div class="ring risk-{escape(label)}" style="--arc:{int(score)}%">'
            f"<div><b>{int(score)}</b><small>{SHORT_LABELS.get(label, '')}</small></div></div>")


def reasons_list(reasons):
    """The part that opens. <details> is built into the browser, so it needs no code."""
    lines = []
    for reason in reasons:
        points = "?" if reason["points"] is None else f"+{reason['points']}"
        lines.append(f"<li><b>{escape(points)}</b><span>{escape(reason['text'])}</span></li>")
    return f"<details><summary>Why this score</summary><ul>{''.join(lines)}</ul></details>"


def card(result, today, query="", chip=None):
    ecosystem = result["ecosystem"]
    facts = " · ".join([
        size_text(result["size_mb"]),
        deps_text(result["direct_dependency_count"]),
        age_text(result["last_release"], today),
    ])
    scored = result["risk_score"] is not None
    address = links.package_link(ecosystem, result["name"], query, chip)
    return (
        f'<div class="card">{risk_ring(result["risk_score"], result["risk_label"])}'
        f'<div class="body"><a class="name" href="{escape(address)}">{escape(result["name"])}</a>'
        f'<span class="tag tag-{escape(ecosystem)}">{escape(TAGS.get(ecosystem, ecosystem))}</span>'
        f'<div class="summary">{escape(result["summary"] or "No summary")}</div>'
        f'<div class="facts">{escape(facts)}</div>'
        f'{reasons_list(result["risk_reasons"]) if scored else ""}</div></div>'
    )


def card_grid(results, today, query="", chip=None):
    cards = "".join(card(result, today, query, chip) for result in results)
    return f'<div class="cards">{cards}</div>'
