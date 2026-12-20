from callprep.engine import analyse_customer
from tests.helpers import brief_for


def test_golden_c003(sources, tmp_path):
    fact = analyse_customer(sources, "C-003")
    assert fact["score"]["score"] == 0
    assert fact["call_type"] == "NEXT_BEST_OFFER"
    travel = next(row for row in fact["gates"]["eligibility"] if row["product_code"] == "SPX_TRAVEL_CC")
    assert travel["eligible"] is True
    result = brief_for(sources, "C-003", tmp_path)
    offer = next(item for item in result["brief"]["offer_ranking"] if item["product_code"] == "SPX_TRAVEL_CC")
    assert offer["status"] == "OFFER"
    assert result["brief"]["approval_status"] == "pending"
    assert result["approval_status"] == "pending"
