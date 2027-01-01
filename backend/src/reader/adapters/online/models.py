"""One door for both services. Keys stay here: no route, log or error ever shows them."""

from dataclasses import dataclass, field

from reader.adapters.guides import read_guide
from reader.adapters.online.failures import Effort
from reader.adapters.online.shapes import Shape, SummaryShape, TranslationShape
from reader.domain.errors import WritingFailed
from reader.domain.summary import Summary
from reader.domain.writers import Service, Writer


@dataclass(frozen=True)
class Keys:
    anthropic: str | None = field(default=None, repr=False)
    openai: str | None = field(default=None, repr=False)

    def has(self, service: Service) -> bool:
        return bool(self._of(service))

    def _of(self, service: Service) -> str | None:
        return {Service.ANTHROPIC: self.anthropic, Service.OPENAI: self.openai}.get(service)

    def get(self, service: Service) -> str:
        key = self._of(service)
        if not key:
            raise WritingFailed("There is no key for this service. See Settings.")
        return key


class Models:
    def __init__(self, keys: Keys) -> None:
        self._keys = keys

    def summarize(self, writer: Writer, content: str) -> tuple[Summary, float]:
        shape, cost = self._ask(writer, "summary", content, SummaryShape, "high")
        return shape.to_domain(), cost

    def translate(self, writer: Writer, content: str) -> tuple[dict[int, str], float]:
        shape, cost = self._ask(writer, "translation", content, TranslationShape, "medium")
        return shape.by_number(), cost

    def _ask[T: Shape](
        self, writer: Writer, guide: str, content: str, shape: type[T], effort: Effort
    ) -> tuple[T, float]:
        key = self._keys.get(writer.service)
        # Imported only when used: they take seconds to load, and most libraries never need them.
        if writer.service is Service.ANTHROPIC:
            from reader.adapters.online.anthropic_api import ask_anthropic as ask
        else:
            from reader.adapters.online.openai_api import ask_openai as ask
        answer, tokens_in, tokens_out = ask(
            key, writer.id, read_guide(guide), content, shape, effort
        )
        return answer, writer.cost(tokens_in, tokens_out)
