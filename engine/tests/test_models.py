from engine.models import join_hyphens


def test_words_the_model_cut_are_joined_again():
    assert join_hyphens("In ninety years.", "En quatre - vingt - dix ans.") == (
        "En quatre-vingt-dix ans."
    )


def test_a_dash_of_the_author_stays():
    assert join_hyphens("He left - at last.", "Il partit - enfin.") == "Il partit - enfin."
