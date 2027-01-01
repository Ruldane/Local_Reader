"""Guessing the language of a book that does not declare one."""

import re

COMMON_WORDS = {
    "en": {"the", "and", "of", "to", "was", "that", "with", "his", "her", "they", "is", "it"},
    "fr": {"le", "la", "les", "et", "des", "une", "dans", "qui", "pas", "elle", "est", "du"},
    "de": {"der", "die", "und", "das", "nicht", "ein", "sie", "mit", "den", "ist", "von", "zu"},
    "es": {"el", "los", "las", "una", "por", "con", "para", "pero", "del", "como", "está", "y"},
    "it": {"il", "che", "di", "gli", "della", "una", "per", "non", "sono", "con", "era", "è"},
}
UNKNOWN = "und"
ENOUGH_EVIDENCE = 3


def guess_language(sample: str) -> str:
    """Return a language code, or `und` when the sample does not say enough."""
    words = re.findall(r"[^\W\d_]+", sample.lower())
    scores = {code: sum(w in common for w in words) for code, common in COMMON_WORDS.items()}
    best = max(scores, key=lambda code: scores[code])
    return best if scores[best] >= ENOUGH_EVIDENCE else UNKNOWN


def primary_language(tag: str) -> str:
    """`en-US` and `en_GB` are both `en`."""
    return re.split(r"[-_]", tag.strip().lower())[0] or UNKNOWN
