"""Where the helper signs in. It starts Claude Code or Codex, which the web server never does."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from time import monotonic

_GONE_AFTER = 10  # seconds without news


@dataclass
class AgentDesk:
    clock: Callable[[], float] = monotonic
    _agents: Sequence[str] = ()
    _seen_at: float | None = field(default=None)

    def sign_in(self, agents: Sequence[str]) -> None:
        self._agents, self._seen_at = tuple(agents), self.clock()

    @property
    def is_open(self) -> bool:
        return self._seen_at is not None and self.clock() - self._seen_at < _GONE_AFTER

    @property
    def agents(self) -> Sequence[str]:
        return self._agents if self.is_open else ()
