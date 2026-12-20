from copy import deepcopy

from callprep.engine import analyse_customer
from callprep.fixture_build import build_customer_fixtures
from callprep.validate import validate_brief


def test_number_allow_list_rejects_invented_percent(sources):
    fact = analyse_customer(sources, "C-002")
    brief = build_customer_fixtures(fact)["lead"]
    bad = deepcopy(brief)
    bad["talking_points"][0]["text"] = "Card spend is down 41%."
    errors = validate_brief(bad, fact)
    assert any("41%" in error or "41" in error for error in errors)

    good = deepcopy(brief)
    good["talking_points"][0]["text"] = "Card spend is down 38%."
    assert validate_brief(good, fact) == []
