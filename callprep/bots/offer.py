from __future__ import annotations

from callprep.bots.common import SHARED_RULES
from callprep.eligibility import offer_bot_payload

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "offer_ranking": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "product_code": {"type": "string"},
                    "rank": {"type": "integer"},
                    "status": {"type": "string", "enum": ["OFFER", "HELD"]},
                    "hold_reason": {"type": "string"},
                    "why": {"type": "string"},
                },
                "required": ["product_code", "rank", "status", "hold_reason", "why"],
            },
        }
    },
    "required": ["offer_ranking"],
}


def run_offer(client, fact: dict) -> dict:
    spend_evidence = [
        row
        for row in fact["evidence"]
        if row["evidence_id"].startswith("EV-TRAVEL-") or row["evidence_id"].startswith("EV-SPEND-")
    ]
    # Retention and engagement calls carry no sales pitch.
    offers = fact["gates"]["offer_inputs"] if fact["call_type"] in {"SERVICE_FIX", "NEXT_BEST_OFFER"} else []
    payload = offer_bot_payload(fact["call_type"], offers, spend_evidence)
    if not payload["offers"]:
        return {"offer_ranking": []}
    return client.complete(
        bot="offer",
        customer_id=fact["customer_id"],
        schema_name="offer_bot",
        schema=SCHEMA,
        system=SHARED_RULES
        + "\nYou are Offer Bot. Rank only the products in the input list. Do not flip HELD to OFFER. Do not add a waiver.",
        user=payload,
    )
