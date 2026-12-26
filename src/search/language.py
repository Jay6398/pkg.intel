"""Finds clear wording that asks for packages in one language, such as "in Python"."""
import re

ECOSYSTEM_OF = {"python": "pypi", "javascript": "npm", "js": "npm", "node": "npm",
                "node.js": "npm", "nodejs": "npm"}
# "(?<![\w.-])" means "not in the middle of a word", so "vue.js" is left alone.
WORD = r"(?<![\w.-])(?:python|javascript|node\.js|nodejs|node|js)(?![\w-])"
LIST = rf"{WORD}(?:\s*(?:,|\bor\b|\band\b)\s*{WORD})*"  # "Python or Node"
PATTERNS = (
    # "Python equivalent", "Node package"
    re.compile(rf"({LIST})(?=\s+(?:equivalent|alternative|version|replacement|library|package|"
               r"module)s?\b)", re.IGNORECASE),
    # "in Python", "for Node": only at the end, or before punctuation or a joining word.
    # "for Python files" describes the task, so it does not count.
    re.compile(rf"\b(?:in|for)\s+({LIST})(?=\s*$|\s*[?!.,;]|\s+(?:with|for|but|that|without|and)\b)",
               re.IGNORECASE),
)


def tidy(text):
    """Remove the gaps left by cutting words out."""
    return re.sub(r"\s+([?!.,;])", r"\1", " ".join(text.split()))


def read(query):
    """(ecosystem or None, the query without the language wording)."""
    found, rest = set(), query
    for pattern in PATTERNS:
        for match in pattern.finditer(rest):
            words = re.findall(WORD, match.group(1), re.IGNORECASE)
            found |= {ECOSYSTEM_OF[word.lower()] for word in words}
        rest = pattern.sub(" ", rest)
    ecosystem = found.pop() if len(found) == 1 else None  # two languages means both
    return ecosystem, tidy(rest) or query
