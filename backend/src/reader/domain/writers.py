"""Who can write a summary or translate a chapter, and about what it costs.

`local` is the default and the only one that never sends a word anywhere.
"""

from dataclasses import dataclass
from enum import StrEnum

from reader.domain.errors import InvalidRequest
from reader.domain.material import summary_length

LOCAL = "local"
PRICES_READ_ON = "2027-01-01"


class Service(StrEnum):
    THIS_PC = "this_pc"
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    AGENT = "agent"  # Claude Code or Codex, already installed and paid for by the reader


@dataclass(frozen=True)
class Writer:
    id: str
    name: str
    service: Service
    input_price: float = 0  # dollars for a million tokens
    output_price: float = 0

    @property
    def is_online(self) -> bool:
        return self.service in (Service.ANTHROPIC, Service.OPENAI)

    def cost(self, tokens_in: float, tokens_out: float) -> float:
        return (tokens_in * self.input_price + tokens_out * self.output_price) / 1_000_000


WRITERS = {
    writer.id: writer
    for writer in (
        Writer(LOCAL, "This PC", Service.THIS_PC),
        Writer("claude-code", "Claude Code", Service.AGENT),
        Writer("codex", "Codex", Service.AGENT),
        # Sonnet first: the app proposes the first one, and it costs half of Opus.
        Writer("claude-sonnet-5-6", "Claude Sonnet 5.6", Service.ANTHROPIC, 2, 10),
        Writer("claude-haiku-5-5", "Claude Haiku 5.5", Service.ANTHROPIC, 0.10, 0.50),
        Writer("claude-opus-5-6", "Claude Opus 5.6", Service.ANTHROPIC, 4, 20),
        Writer("gpt-6.3-astra", "GPT 6.3 Astra", Service.OPENAI, 8, 40),
        Writer("gpt-6.2-sol", "GPT 6.2 Sol", Service.OPENAI, 2, 10),
        Writer("gpt-6-luna", "GPT 6 Luna", Service.OPENAI, 0.10, 0.50),
    )
}

# Estimates lean high on purpose: a pleasant surprise is better than the other kind.
_CHARACTERS_PER_TOKEN = 3
_GUIDE = 2_500
_THINKING = 5_000  # with the fields that come on top
_TOKENS_PER_WORD_WRITTEN = 2.5  # with the sources each sentence has to name
CHARACTERS_PER_WORD = 6
_TRANSLATION_GROWTH = 1.5


def find_writer(writer_id: str) -> Writer:
    if writer_id not in WRITERS:
        raise InvalidRequest("This choice does not exist.")
    return WRITERS[writer_id]


def summary_estimate(writer: Writer, characters: int) -> float:
    written = summary_length(round(characters / CHARACTERS_PER_WORD)) * _TOKENS_PER_WORD_WRITTEN
    return writer.cost(_GUIDE + characters / _CHARACTERS_PER_TOKEN, _THINKING + written)


def translation_price(writer: Writer) -> float:
    """Dollars for one million characters of the book."""
    tokens = 1_000_000 / _CHARACTERS_PER_TOKEN
    return writer.cost(tokens * _TRANSLATION_GROWTH, tokens * _TRANSLATION_GROWTH)
