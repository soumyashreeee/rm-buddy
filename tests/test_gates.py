from copy import deepcopy

from callprep.eligibility import offer_bot_payload
from callprep.engine import analyse_customer
from callprep.gates import apply_gates
from callprep.configload import load_gates
from callprep.metrics import customer_metrics


def test_consent_block(sources):
    metrics = customer_metrics(sources, "C-003", load_gates())
    metrics = deepcopy(metrics)
    metrics["call_consent"] = False
    gates = apply_gates(metrics, sources["catalog"], load_gates())
    assert gates["listed"] is False
    assert "CONSENT_BLOCK" in gates["flags"]


def test_frequency_cap(sources):
    metrics = customer_metrics(sources, "C-003", load_gates())
    metrics = deepcopy(metrics)
    metrics["recent_contact_count"] = 2
    gates = apply_gates(metrics, sources["catalog"], load_gates())
    assert gates["listed"] is False
    assert "FREQUENCY_CAP" in gates["flags"]


def test_offer_payload_omits_age_and_income(sources):
    fact = analyse_customer(sources, "C-003")
    payload = offer_bot_payload(fact["call_type"], fact["gates"]["offer_inputs"], [])
    blob = str(payload)
    assert "age_years" not in blob
    assert "monthly_income" not in blob
    assert "age" not in payload
    assert "income" not in payload
