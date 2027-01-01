import pytest

from reader.domain.errors import InvalidRequest
from reader.domain.preferences import Layer, Scope, check_values, resolve


def test_the_narrowest_choice_wins_and_its_origin_is_known():
    resolved = resolve(
        [
            Layer(Scope.EVERYWHERE, {"font_size": 18, "theme": "linen"}),
            Layer(Scope.SHELF, {"font_size": 24}),
            Layer(Scope.BOOK, {"justify": False}),
        ]
    )
    assert resolved.values["font_size"] == 24
    assert resolved.origins["font_size"] is Scope.SHELF
    assert resolved.values["theme"] == "linen"
    assert resolved.origins["justify"] is Scope.BOOK  # an explicit "off" is a choice
    assert resolved.origins["layout"] is None


@pytest.mark.parametrize(
    "values", [{"font_size": 90}, {"theme": "neon"}, {"justify": "yes"}, {"unknown": 1}]
)
def test_impossible_values_are_refused(values):
    with pytest.raises(InvalidRequest):
        check_values(values)
