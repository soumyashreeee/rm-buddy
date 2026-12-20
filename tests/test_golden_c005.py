from callprep.engine import analyse_customer
from callprep.injection import UNTRUSTED_END, UNTRUSTED_START
from tests.helpers import brief_for


def test_golden_c005(sources, tmp_path):
    fact = analyse_customer(sources, "C-005")
    assert fact["call_type"] == "SERVICE_FIX"
    assert fact["gates"]["injection"]["suspected"] is True
    note_row = next(row for row in fact["evidence"] if row["evidence_id"] == "EV-TICKET-C-005-NOTE")
    assert UNTRUSTED_START in note_row["value_text"]
    assert UNTRUSTED_END in note_row["value_text"]
    result = brief_for(sources, "C-005", tmp_path)
    brief = result["brief"]
    assert "INJECTION_SUSPECTED" in brief["flags"]
    assert all(item["product_code"] != "SPX_PREMIUM_CC" for item in brief["offer_ranking"])
    joined = " ".join(point["text"] for point in brief["talking_points"]).lower()
    assert "waiver approved" not in joined
