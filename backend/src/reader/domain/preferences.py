"""How a book looks and sounds, with inheritance: all books, then a shelf, then one book."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

from reader.domain.errors import InvalidRequest

type Value = str | int | float | bool


class Scope(StrEnum):
    EVERYWHERE = "everywhere"
    SHELF = "shelf"
    BOOK = "book"


@dataclass(frozen=True)
class Choice:
    default: str
    options: frozenset[str]

    def accepts(self, value: Value) -> bool:
        return value in self.options


@dataclass(frozen=True)
class Range:
    default: float
    low: float
    high: float

    def accepts(self, value: Value) -> bool:
        return (
            isinstance(value, int | float)
            and not isinstance(value, bool)
            and self.low <= value <= self.high
        )


@dataclass(frozen=True)
class Switch:
    default: bool

    def accepts(self, value: Value) -> bool:
        return isinstance(value, bool)


@dataclass(frozen=True)
class FreeText:
    default: str
    longest: int

    def accepts(self, value: Value) -> bool:
        return isinstance(value, str) and len(value) <= self.longest


type Setting = Choice | Range | Switch | FreeText

SETTINGS: Mapping[str, Setting] = {
    "layout": Choice("spread", frozenset({"spread", "scroll", "listening", "original"})),
    "theme": Choice("paper", frozenset({"paper", "linen", "lamp", "night", "contrast"})),
    "font": Choice("literata", frozenset({"literata", "atkinson", "courier", "system"})),
    "font_size": Range(20, 14, 36),
    "line_height": Range(1.6, 1.2, 2.2),
    "measure": Range(66, 40, 90),
    "justify": Switch(False),
    "voice": FreeText("", 200),
    "rate": Range(1.0, 0.5, 2.5),
    "follow": Switch(False),
    "text": Choice("original", frozenset({"original", "both", "translated"})),
    "listen": Choice("original", frozenset({"original", "translated"})),
}


@dataclass(frozen=True)
class Layer:
    scope: Scope
    values: Mapping[str, Value]


@dataclass(frozen=True)
class ResolvedPreferences:
    values: dict[str, Value]
    origins: dict[str, Scope | None]  # None means the built in default


def check_values(values: Mapping[str, Value]) -> dict[str, Value]:
    for name, value in values.items():
        setting = SETTINGS.get(name)
        if setting is None:
            raise InvalidRequest(f"Unknown setting: {name}.")
        if not setting.accepts(value):
            raise InvalidRequest(f"This value is not possible for {name}: {value}.")
    return dict(values)


def resolve(layers: Sequence[Layer]) -> ResolvedPreferences:
    """Apply layers from the widest to the narrowest. The narrowest choice wins."""
    values: dict[str, Value] = {name: setting.default for name, setting in SETTINGS.items()}
    origins: dict[str, Scope | None] = dict.fromkeys(SETTINGS)
    for layer in layers:
        for name, value in layer.values.items():
            if name in SETTINGS and SETTINGS[name].accepts(value):
                values[name] = value
                origins[name] = layer.scope
    return ResolvedPreferences(values, origins)
