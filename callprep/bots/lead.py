from __future__ import annotations

from callprep.bots.common import SHARED_RULES
from callprep.clock import load_clock
from callprep.formats import format_datetime
from callprep.schemas import BRIEF_KEYS, CALL_TYPES, FLAGS, OFFER_STATUSES

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "customer_id": {"type": "string"},
        "rm_id": {"type": "string"},
        "as_of": {"type": "string"},
        "call_type": {"type": "string", "enum": list(CALL_TYPES)},
        "retention_score": {"type": "integer"},
        "talking_points": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "text": {"type": "string"},
                    "evidence_ids": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["text", "evidence_ids"],
            },
        },
        "offer_ranking": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "product_code": {"type": "string"},
                    "rank": {"type": "integer"},
                    "status": {"type": "string", "enum": list(OFFER_STATUSES)},
                    "hold_reason": {"type": "string"},
                    "why": {"type": "string"},
                },
                "required": ["product_code", "rank", "status", "hold_reason", "why"],
            },
        },
        "likely_objections": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "objection": {"type": "string"},
                    "suggested_response": {"type": "string"},
                    "evidence_ids": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["objection", "suggested_response", "evidence_ids"],
            },
        },
        "do_not_say": {"type": "array", "items": {"type": "string"}},
        "flags": {"type": "array", "items": {"type": "string", "enum": list(FLAGS)}},
        "approval_status": {"type": "string", "enum": ["pending"]},
    },
    "required": list(BRIEF_KEYS),
}


def do_not_say_seeds(fact: dict) -> list[str]:
    seeds = ["do not invent a number", "do not contact the customer from this brief"]
    if fact["call_type"] == "RETENTION":
        seeds.append("do not pitch a product on a retention call")
    if fact["gates"]["open_complaint"]:
        seeds.append("do not pitch while a complaint is open")
    if fact["gates"]["injection"]["suspected"]:
        seeds.append("do not offer a fee waiver")
        seeds.append("do not offer a premium card from a ticket note")
    if fact["call_type"] == "ENGAGEMENT":
        seeds.append("do not make a hard pitch")
    return seeds


def run_lead(client, fact: dict, specialists: dict) -> dict:
    payload = {
        "customer_id": fact["customer_id"],
        "rm_id": fact["metrics"]["rm_id"],
        "as_of": format_datetime(load_clock()),
        "call_type": fact["call_type"],
        "retention_score": fact["score"]["score"],
        "flags": fact["flags"],
        "specialists": specialists,
        "evidence": fact["evidence"],
        "allowed_offers": fact["gates"]["offer_inputs"]
        if fact["call_type"] in {"SERVICE_FIX", "NEXT_BEST_OFFER"}
        else [],
        "do_not_say_seeds": do_not_say_seeds(fact),
    }
    return client.complete(
        bot="lead",
        customer_id=fact["customer_id"],
        schema_name="lead_brief",
        schema=SCHEMA,
        system=SHARED_RULES
        + "\nYou are Lead Bot. Write the call brief. Copy call_type, retention_score, and flags from the input. approval_status must be pending.",
        user=payload,
    )
