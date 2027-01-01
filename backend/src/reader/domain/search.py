"""What a search means: which forms of a word count as the same, and what a result shows.

Each word is reduced to a root, in the text and in the question alike: `signing` and `signed`
both become `sign`. The rules are short on purpose. They know English and French. In another
language a word has to be typed as it is written, with or without its accents.
"""

import re
import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from functools import lru_cache

# The interface turns these two characters into highlighting. They never occur in book text.
MATCH_START = "\ue000"
MATCH_END = "\ue001"
INFLECTED = ("en", "fr")  # languages with rules of their own

_WORD = re.compile(r"[^\W_]+")
_TYPED = re.compile(r'(-?)"([^"]*)"|(-?)(\S+)')
_LIGATURES = str.maketrans({"œ": "oe", "æ": "ae", "ß": "ss", "ø": "o", "ł": "l"})
_SHORTEST_ROOT = 3
_EXCERPT_WORDS = 32
_WORDS_BEFORE = 6

_FRENCH_ENDINGS = (
    "issaient", "eraient", "iraient", "issait", "issant", "issent", "erait", "irait",
    "aient", "aise", "ante", "ente", "erai", "irai", "ait", "ant", "ent", "era", "ira",
    "ai", "er", "ez", "ee", "ie", "ir", "a", "e", "i",
)  # fmt: skip


@dataclass(frozen=True)
class Wish:
    """Phrases that must all be in a passage, and phrases that must not."""

    wanted: list[list[str]] = field(default_factory=list)
    unwanted: list[list[str]] = field(default_factory=list)


def read_query(query: str) -> list[Wish]:
    """`"exact words"`, `-without`, and `or` between two wishes. One wish is enough."""
    wishes = [Wish()]
    for minus, quoted, other_minus, plain in _TYPED.findall(query):
        if plain.lower() == "or" and not other_minus:
            wishes.append(Wish())
        elif words := _WORD.findall(quoted or plain):
            wish = wishes[-1]
            (wish.unwanted if minus or other_minus else wish.wanted).append(words)
    return [wish for wish in wishes if wish.wanted]


def word_roots(text: str, language: str) -> str:
    """What the index keeps of a passage."""
    return " ".join(roots_of(_WORD.findall(text), language))


def roots_of(words: Iterable[str], language: str) -> list[str]:
    return [_root(word, language) for word in words]


def excerpt(text: str, words: Sequence[str], language: str) -> str:
    """The stretch of text with the most matches, each between MATCH_START and MATCH_END."""
    wanted = {_root(word, code) for word in words for code in (*INFLECTED, "")}
    found = list(_WORD.finditer(text))
    hits = [n for n, word in enumerate(found) if _root(word[0], language) in wanted]
    if not hits:
        return " ".join(text.split()[:_EXCERPT_WORDS])
    best = max(hits, key=lambda hit: sum(hit <= n < hit + _EXCERPT_WORDS // 2 for n in hits))
    last = min(len(found), max(0, best - _WORDS_BEFORE) + _EXCERPT_WORDS) - 1
    first = max(0, min(best - _WORDS_BEFORE, last - _EXCERPT_WORDS + 1))
    shown = []
    position = 0 if first == 0 else found[first].start()
    for hit in (n for n in hits if first <= n <= last):
        start, end = found[hit].span()
        shown += [text[position:start], MATCH_START, text[start:end], MATCH_END]
        position = end
    shown.append(text[position:] if last == len(found) - 1 else text[position : found[last].end()])
    return "".join(shown)


@lru_cache(maxsize=50_000)
def _root(word: str, language: str) -> str:
    plain = unicodedata.normalize("NFKD", word.lower().translate(_LIGATURES))
    plain = "".join(letter for letter in plain if letter.isalnum())
    if len(plain) <= _SHORTEST_ROOT or not plain.isalpha():
        return plain
    match language:
        case "en":
            return _english(plain)
        case "fr":
            return _french(plain)
    return plain


def _english(word: str) -> str:
    """parties and party, signing and signed, making and make, runs and running."""
    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith("s") and not word.endswith(("ss", "us", "is")):
        word = word[:-1]
    for ending in ("ing", "ed"):
        start = word.removesuffix(ending)
        if start != word and len(start) >= _SHORTEST_ROOT and re.search("[aeiouy]", start):
            word = start
            if word[-1] == word[-2] and word[-1] not in "aeiouylsz":
                word = word[:-1]
            break
    if word.endswith("e") and len(word) > _SHORTEST_ROOT:
        word = word[:-1]
    return word[:-1] + "i" if word.endswith("y") else word


def _french(word: str) -> str:
    """chevaux and cheval, regardait and regarder, petites and petit."""
    if word.endswith("aux") and len(word) > 4:
        word = word[:-3] + "al"
    elif word[-1] in "sx":
        word = word[:-1]
    for ending in _FRENCH_ENDINGS:
        if word.endswith(ending) and len(word) - len(ending) >= _SHORTEST_ROOT:
            return word[: -len(ending)]
    return word
