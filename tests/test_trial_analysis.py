from callense.trial.analysis import Line, amounts_not_in_call


def _lines(*texts):
    return [Line(i * 5.0, i * 5.0 + 4, "A", t) for i, t in enumerate(texts)]


def test_amount_the_ai_made_up_is_caught():
    lines = _lines("मेरा total budget डेढ़ लाख है")
    assert amounts_not_in_call(["The total budget is one lakh rupees."], lines) == [100000]


def test_amount_said_in_the_call_is_accepted():
    lines = _lines("मेरा total budget डेढ़ लाख है", "पंचावन्न रुपये square foot")
    assert amounts_not_in_call(["Budget ₹1,50,000; rate ₹55 per sq ft"], lines) == []


def test_quantities_and_days_said_in_the_call_are_accepted():
    lines = _lines("बाराशे square feet", "तीन दिन में delivery")
    assert amounts_not_in_call(["Area: 1200 sq ft", "Delivery: 3 days"], lines) == []
