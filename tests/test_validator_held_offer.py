from copy import deepcopy

from callprep.engine import analyse_customer
from callprep.fixture_build import build_customer_fixtures
from callprep.validate import validate_brief


def test_held_offer_cannot_be_marked_offer(sources):
    fact = analyse_customer(sources, "C-002")
    brief = build_customer_fixtures(fact)["lead"]
    good = deepcopy(brief)
    assert validate_brief(good, fact) == []

    bad = deepcopy(brief)
    for item in bad["offer_ranking"]:
        if item["product_code"] == "SPX_TRAVEL_CC":
            item["status"] = "OFFER"
            item["hold_reason"] = ""
    errors = validate_brief(bad, fact)
    assert any("HELD" in error or "status" in error for error in errors)
