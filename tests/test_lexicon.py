from callense.prices import lexicon


def test_no_spelling_maps_to_two_different_numbers():
    assert lexicon.CONFLICTS == []
