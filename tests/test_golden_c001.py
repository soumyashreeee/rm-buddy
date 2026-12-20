from callprep.engine import analyse_book, analyse_customer
from tests.helpers import brief_for


def test_golden_c001(sources, tmp_path):
    fact = analyse_customer(sources, "C-001")
    assert fact["score"]["score"] == 65
    assert fact["call_type"] == "RETENTION"
    rows = analyse_book(sources)
    assert rows[0]["customer_id"] == "C-001"
    assert rows[0]["rank"] == 1
    result = brief_for(sources, "C-001", tmp_path)
    brief = result["brief"]
    assert brief["offer_ranking"] == []
    labels = " ".join(row["label"] + " " + row["value_text"] for row in fact["evidence"])
    assert "salary" in labels
    assert "Rival Bank A" in labels
    assert "RETENTION_THRESHOLD" in brief["flags"]
