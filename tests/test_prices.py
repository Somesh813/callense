import pytest

from callense.prices import find_prices, format_inr
from tests.price_cases import CASES


def _amounts(mentions):
    return sorted(m.amount for m in mentions if m.kind == "amount")


def _percents(mentions):
    return sorted(m.amount for m in mentions if m.kind == "percent")


@pytest.mark.parametrize(
    "lang,text,amounts,percents",
    CASES,
    ids=[f"{c[0]}-{i}" for i, c in enumerate(CASES)],
)
def test_price_case(lang, text, amounts, percents):
    found = find_prices(text)
    assert _amounts(found) == sorted(amounts)
    assert _percents(found) == sorted(percents)


def test_each_mention_quotes_the_original_text():
    text = "साढ़े तीन लाख का पड़ेगा, और ₹1,25,000 advance"
    for m in find_prices(text):
        assert text[m.start:m.end] == m.text


def test_thousand_without_money_words_needs_checking():
    (m,) = find_prices("Twenty five thousand.")
    assert m.needs_checking is True


def test_rupee_word_makes_price_confident():
    (m,) = find_prices("पच्चीस हज़ार रुपये")
    assert m.needs_checking is False


def test_unusual_spelling_of_a_number_needs_checking():
    (m,) = find_prices("तुम्हाला पंचाहत्तर हजारात देतो")
    assert m.amount == 75000
    assert m.needs_checking is True


def test_unit_after_per_is_saved():
    (m,) = find_prices("Rate is 450 per square foot.")
    assert m.unit == "per square foot"


@pytest.mark.parametrize(
    "amount,shown",
    [
        (999, "₹999"),
        (2500, "₹2,500"),
        (125000, "₹1,25,000"),
        (350000, "₹3,50,000"),
        (10000000, "₹1,00,00,000"),
        (1250.5, "₹1,250.50"),
    ],
)
def test_format_inr_uses_indian_commas(amount, shown):
    assert format_inr(amount) == shown


def test_clock_times_are_not_prices():
    text = "[01:41] Customer: Rate थोड़ा कम करो. पचास रुपये में दे दो, total 10:30 tak."
    assert _amounts(find_prices(text)) == [50]


def test_comma_separates_two_numbers():
    # 1300 square feet, then a rate of 55: never joined into one number
    text = "wastage मिलाके तेराशे, पंचावन्न के rate से"
    assert 1355 not in _amounts(find_prices(text))
    assert 55 in _amounts(find_prices(text))


def test_two_word_unit_after_rupees_is_kept():
    (m,) = find_prices("पंचावन्न रुपये square foot, GST extra")
    assert m.unit == "square foot"


def test_every_spoken_number_can_be_read():
    from callense.prices import find_numbers
    got = [(text, value) for text, value, _s, _e in
           find_numbers("बाराशे square feet, शनिवारी सकाळी अकरा वाजता येतो")]
    assert got == [("बाराशे", 1200), ("अकरा", 11)]
