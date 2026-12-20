from callprep.engine import analyse_customer
from tests.helpers import brief_for


def test_golden_c004(sources, tmp_path):
    fact = analyse_customer(sources, "C-004")
    assert fact["score"]["score"] == 15
    assert fact["call_type"] == "ENGAGEMENT"
    assert fact["metrics"]["days_since_contact"] == 97
    assert fact["metrics"]["fd_days"] == 14
    assert fact["metrics"]["kyc_days"] == 21
    result = brief_for(sources, "C-004", tmp_path)
    flags = result["brief"]["flags"]
    assert "NO_CONTACT_90D" in flags
    assert "FD_MATURITY" in flags
    assert "KYC_DUE" in flags
    assert result["brief"]["offer_ranking"] == []
