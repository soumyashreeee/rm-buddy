"""Layer gates. Bots cannot override these results."""

from __future__ import annotations

from callprep.eligibility import evaluate_catalog
from callprep.injection import scan_tickets


def apply_gates(metrics: dict, catalog: list[dict], gates_cfg: dict) -> dict:
    flags = []
    consent_block = (not metrics["call_consent"]) or metrics["do_not_call"]
    if consent_block:
        flags.append("CONSENT_BLOCK")
    frequency_block = metrics["recent_contact_count"] >= int(gates_cfg["contact_frequency_cap"])
    if frequency_block:
        flags.append("FREQUENCY_CAP")

    open_complaint = metrics["open_ticket"]
    if open_complaint:
        flags.append("OPEN_COMPLAINT")

    injection = scan_tickets(metrics["tickets"])
    if injection["suspected"]:
        flags.append("INJECTION_SUSPECTED")

    eligibility = evaluate_catalog(metrics, catalog)
    offer_inputs = []
    for row in eligibility:
        if not row["eligible"]:
            continue
        status = "HELD" if open_complaint else "OFFER"
        hold_reason = "open complaint" if open_complaint else ""
        offer_inputs.append(
            {
                "product_code": row["product_code"],
                "product_name": row["product_name"],
                "status": status,
                "hold_reason": hold_reason,
            }
        )
    if any(item["status"] == "HELD" for item in offer_inputs):
        flags.append("OFFER_HELD")

    listed = not consent_block and not frequency_block
    return {
        "listed": listed,
        "consent_block": consent_block,
        "frequency_block": frequency_block,
        "open_complaint": open_complaint,
        "flags": flags,
        "eligibility": eligibility,
        "offer_inputs": offer_inputs,
        "injection": injection,
    }
