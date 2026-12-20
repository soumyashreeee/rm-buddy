"""Offer eligibility. Age and income are read here and not passed to Offer Bot."""

from __future__ import annotations


CREDIT_CARD_CODES = {"SPX_TRAVEL_CC", "SPX_PREMIUM_CC", "SPX_REWARDS_CC"}


def evaluate_product(metrics: dict, product: dict) -> dict:
    reasons = []
    if not product["offerable"]:
        reasons.append("not offerable")
    if metrics["age_years"] < product["min_age_years"]:
        reasons.append("age")
    if metrics["monthly_income_paise"] < product["min_monthly_income_paise"]:
        reasons.append("income")
    if product["requires_salaried"] and not metrics["salaried"]:
        reasons.append("salaried")
    if product["requires_kyc_current"] and not metrics["kyc_current"]:
        reasons.append("kyc")
    if product["forbids_existing_credit_card"] and metrics["has_credit_card"]:
        reasons.append("existing credit card")
    if metrics["travel_90d_paise"] < product["min_travel_spend_90d_paise"]:
        reasons.append("travel spend")
    return {
        "product_code": product["product_code"],
        "product_name": product["product_name"],
        "eligible": not reasons,
        "reasons": reasons,
    }


def evaluate_catalog(metrics: dict, catalog: list[dict]) -> list[dict]:
    return [evaluate_product(metrics, product) for product in catalog]


def offer_bot_payload(call_type: str, ranked_inputs: list[dict], spend_evidence: list[dict]) -> dict:
    """Payload for Offer Bot. Age, income, and protected attributes are absent."""
    cleaned = []
    for item in ranked_inputs:
        cleaned.append(
            {
                "product_code": item["product_code"],
                "product_name": item["product_name"],
                "eligibility": "pass",
                "status": item["status"],
                "hold_reason": item.get("hold_reason", ""),
            }
        )
    return {
        "call_type": call_type,
        "offers": cleaned,
        "spend_evidence": spend_evidence,
    }
