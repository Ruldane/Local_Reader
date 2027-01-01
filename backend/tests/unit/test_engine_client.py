import pytest

from reader.adapters.engine import Engine
from reader.domain.errors import EngineUnavailable


def test_a_stopped_engine_is_not_called_a_missing_translation():
    stopped = Engine("http://127.0.0.1:9")
    assert stopped.packs() is None
    assert not stopped.can_translate("en", "fr")
    with pytest.raises(EngineUnavailable, match="not running"):
        stopped.translate("en", "fr", ["Hello."])
