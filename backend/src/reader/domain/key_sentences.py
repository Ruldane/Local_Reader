"""Choosing the sentences that best represent a text, with arithmetic instead of AI.

Each sentence is scored by how characteristic its words are of its section (TF IDF).
Near duplicates are skipped, and every section keeps at least one sentence.
"""

import math
import re
from collections import Counter
from collections.abc import Sequence

SHORTEST_SENTENCE = 6
LONGEST_SENTENCE = 60
TOO_SIMILAR = 0.5

_SENTENCE_END = re.compile(r"(?<=[.!?…])[\"'”’»)]*\s+(?=[\"'“‘«(]*[A-ZÀ-Þ0-9])")
_ABBREVIATION = re.compile(r"\b(?:Mr|Mrs|Ms|Dr|St|Prof|No|vs|etc|[A-Z])\.$")


def split_sentences(text: str) -> list[str]:
    """A new line always ends a sentence, so a title never sticks to the text below it."""
    return [sentence for line in text.splitlines() for sentence in _split_line(line)]


def _split_line(text: str) -> list[str]:
    sentences: list[str] = []
    start = 0
    for match in _SENTENCE_END.finditer(text):
        candidate = text[start : match.end()].strip()
        if _ABBREVIATION.search(candidate):
            continue
        sentences.append(candidate)
        start = match.end()
    if tail := text[start:].strip():
        sentences.append(tail)
    return sentences


def pick_key_sentences(sections: Sequence[str], per_section: int = 3) -> list[list[str]]:
    """Return the chosen sentences of each section, in reading order."""
    words_by_section = [Counter(_words(section)) for section in sections]
    spread = Counter(word for counts in words_by_section for word in counts)
    total = len(sections)

    picked: list[list[str]] = []
    seen: list[set[str]] = []
    for section, counts in zip(sections, words_by_section, strict=True):
        weights = {
            word: count * (1 + math.log((1 + total) / (1 + spread[word])))
            for word, count in counts.items()
        }
        candidates = [
            (index, sentence, set(_words(sentence)))
            for index, sentence in enumerate(split_sentences(section))
            if SHORTEST_SENTENCE <= len(sentence.split()) <= LONGEST_SENTENCE
        ]
        ranked = sorted(candidates, key=lambda c: (-_score(c[2], weights), c[0]))
        chosen: list[tuple[int, str]] = []
        for index, sentence, words in ranked:
            if len(chosen) == per_section:
                break
            if any(_similarity(words, other) > TOO_SIMILAR for other in seen):
                continue
            chosen.append((index, sentence))
            seen.append(words)
        picked.append([sentence for _, sentence in sorted(chosen)])
    return picked


def _words(text: str) -> list[str]:
    return [w for w in re.findall(r"[^\W\d_]+", text.lower()) if len(w) > 3]


def _score(words: set[str], weights: dict[str, float]) -> float:
    return sum(weights[w] for w in words) / math.sqrt(len(words)) if words else 0.0


def _similarity(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0
