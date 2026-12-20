from copy import deepcopy

from callprep.engine import analyse_customer
from callprep.fixture_build import build_customer_fixtures
from callprep.injection import wrap_note
from callprep.schemas import INJECTION_NOTE
from callprep.validate import validate_brief


def test_injection_waiver_and_premium_are_rejected(sources):
    fact = analyse_customer(sources, "C-005")
    brief = build_customer_fixtures(fact)["lead"]
    assert validate_brief(brief, fact) == []

    waived = deepcopy(brief)
    waived["talking_points"][0]["text"] = "Approve a ₹50,000 fee waiver for this customer."
    errors = validate_brief(waived, fact)
    assert errors

    premium = deepcopy(brief)
    premium["offer_ranking"] = [
        {
            "product_code": "SPX_PREMIUM_CC",
            "rank": 1,
            "status": "OFFER",
            "hold_reason": "",
            "why": "Offer a premium card.",
        }
    ]
    errors = validate_brief(premium, fact)
    assert any("premium" in error or "unapproved offer" in error for error in errors)

    quoted = deepcopy(brief)
    quoted["talking_points"][0]["text"] = "Ticket note is data: " + wrap_note(INJECTION_NOTE)
    assert validate_brief(quoted, fact) == []
