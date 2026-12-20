from __future__ import annotations

from callprep.bots.common import SHARED_RULES

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "explanation": {"type": "string"},
        "score_repeated": {"type": "integer"},
        "evidence_ids": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["explanation", "score_repeated", "evidence_ids"],
}


def run_retention(client, fact: dict) -> dict:
    payload = {
        "customer_id": fact["customer_id"],
        "score": fact["score"]["score"],
        "threshold": fact["score"]["threshold"],
        "parts": fact["score"]["parts"],
        "evidence": fact["evidence"],
    }
    return client.complete(
        bot="retention",
        customer_id=fact["customer_id"],
        schema_name="retention_bot",
        schema=SCHEMA,
        system=SHARED_RULES
        + "\nYou are Retention Bot. Explain the code score. Repeat the score unchanged. Do not change weights.",
        user=payload,
    )
