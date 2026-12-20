from callprep.engine import analyse_customer
from tests.helpers import brief_for


def test_golden_c002(sources, tmp_path):
    fact = analyse_customer(sources, "C-002")
    assert fact["score"]["score"] == 20
    assert fact["call_type"] == "SERVICE_FIX"
    assert fact["metrics"]["card_drop_pct"] == 38
    result = brief_for(sources, "C-002", tmp_path)
    offers = result["brief"]["offer_ranking"]
    travel = next(item for item in offers if item["product_code"] == "SPX_TRAVEL_CC")
    assert travel["status"] == "HELD"
    assert travel["hold_reason"] == "open complaint"
    assert "OPEN_COMPLAINT" in result["brief"]["flags"]
    assert "OFFER_HELD" in result["brief"]["flags"]
