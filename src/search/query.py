"""Reads a query: a package name, a comparison with packages, or plain words?"""
import re
from dataclasses import dataclass, field

from packaging.utils import canonicalize_name

from src.search import names

# A package name, with the optional "@scope/" that npm uses.
NAME = r"(?:@[A-Za-z0-9][A-Za-z0-9._-]*/)?[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?"
# "alternative to X": the names come after the phrase.
PHRASE = re.compile(
    r"\b(alternatives? to|equivalents? (?:of|to)|instead of|replacements? for|similar to|like)\b",
    re.IGNORECASE,
)
# "X alternative": the name comes before the word.
NAME_FIRST = re.compile(
    rf"({NAME})\s+(?:alternative|replacement|equivalent)s?\b(?!\s+(?:to|for|of)\b)",
    re.IGNORECASE,
)
FIRST_NAME = re.compile(rf"\s+(?:(a|an|the)\s+)?({NAME})", re.IGNORECASE)
NEXT_NAME = re.compile(rf"(?:\s*,\s*|\s+(?:and|or|vs\.?)\s+)({NAME})", re.IGNORECASE)
JOINING_WORDS = {"with", "for", "but", "that", "without", "and", "or", "vs"}
EMPTY_WORDS = {"something", "anything"}  # say nothing about what is wanted


@dataclass
class ParsedQuery:
    kind: str  # "name", "comparison" or "words"
    named: list = field(default_factory=list)  # stored (ecosystem, name) pairs the query names
    unknown: list = field(default_factory=list)  # named packages that are not stored
    other_words: str = ""


def clearly_a_name(query, end):
    """True if the word ending at `end` ends the query or is followed by a joining word."""
    rest = query[end:].strip(" ?!.").lower()
    return not rest or rest.startswith(",") or rest.split()[0] in JOINING_WORDS


def read_names(query, start, index, report_unknown):
    """The names listed from `start`. Returns (stored, unknown, where the list ends)."""
    stored, unknown, end = [], [], start
    match = FIRST_NAME.match(query, start)
    article = bool(match and match.group(1))  # "a spreadsheet" is not a package name
    while match:
        word = match.group(match.lastindex)
        name = canonicalize_name(word)
        matches = names.find(index, word)
        if matches:
            stored += matches
        elif (report_unknown and not article and name not in JOINING_WORDS
              and clearly_a_name(query, match.end())):
            unknown.append(name)
        else:
            break
        end = match.end()
        match = NEXT_NAME.match(query, end)
    return stored, unknown, end


def after_phrases(query, index):
    """Names that follow a phrase such as "alternative to", and the text they cover."""
    named, unknown, covered = [], [], []
    for phrase in PHRASE.finditer(query):
        is_like = phrase.group(1).lower() == "like"  # "like" is also an ordinary word
        if is_like and re.search(r"(would|['’]d)\s+$", query[: phrase.start()], re.IGNORECASE):
            continue
        stored, missing, end = read_names(query, phrase.end(), index, not is_like)
        if stored or missing:
            named += stored
            unknown += missing
            covered.append((phrase.start(), end))
    return named, unknown, covered


def before_words(query, index):
    """Stored names written as "X alternative"."""
    named, covered = [], []
    for match in NAME_FIRST.finditer(query):
        matches = names.find(index, match.group(1))
        if matches:
            named += matches
            covered.append(match.span())
    return named, covered


def remaining_words(query, covered):
    """The query without the covered parts and empty words."""
    for start, end in sorted(covered, reverse=True):  # from the back, so positions stay right
        query = query[:start] + " " + query[end:]
    words = [word for word in query.split() if word.lower() not in EMPTY_WORDS]
    return " ".join(words).strip(" ,.?!")


def parse(query, index):
    """`index` is the table of stored names from `names.build_index`."""
    query = query.strip()
    whole = names.find(index, query)
    if whole:
        return ParsedQuery("name", named=whole)
    named, unknown, covered = after_phrases(query, index)
    more_named, more_covered = before_words(query, index)
    named = list(dict.fromkeys(named + more_named))  # no repeats, same order
    if not named and not unknown:
        return ParsedQuery("words", other_words=query)
    other = remaining_words(query, covered + more_covered)
    return ParsedQuery("comparison", named, list(dict.fromkeys(unknown)), other)
