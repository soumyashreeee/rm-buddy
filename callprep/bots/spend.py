from __future__ import annotations

from callprep.bots.common import SHARED_RULES, specialist_schema

SCHEMA = specialist_schema()


def run_spend(client, fact: dict) -> dict:
    metrics = fact["metrics"]
    payload = {
        "customer_id": fact["customer_id"],
        "card_drop_pct": metrics["display"]["card_drop_pct"],
        "card_spend_oldest": metrics["display"]["card_spend_oldest"],
        "card_spend_latest": metrics["display"]["card_spend_latest"],
        "travel_prior": metrics["display"]["travel_prior"],
        "travel_latest": metrics["display"]["travel_latest"],
        "travel_90d": metrics["display"]["travel_90d"],
        "evidence": fact["evidence"],
    }
    return client.complete(
        bot="spend",
        customer_id=fact["customer_id"],
        schema_name="spend_analyst",
        schema=SCHEMA,
        system=SHARED_RULES + "\nYou are Spend Analyst. Summarise spend facts. Do not recommend a product.",
        user=payload,
    )
