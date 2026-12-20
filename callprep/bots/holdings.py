from __future__ import annotations

from callprep.bots.common import SHARED_RULES, specialist_schema
from callprep.formats import format_inr

SCHEMA = specialist_schema()


def run_holdings(client, fact: dict) -> dict:
    holdings = []
    for row in fact["metrics"]["holdings"]:
        holdings.append(
            {
                "product_code": row["product_code"],
                "status": row["status"],
                "balance": format_inr(row["balance_paise"]),
                "maturity_on": row["maturity_on"],
            }
        )
    payload = {
        "customer_id": fact["customer_id"],
        "holdings": holdings,
        "has_credit_card": fact["metrics"]["has_credit_card"],
        "evidence": fact["evidence"],
    }
    return client.complete(
        bot="holdings",
        customer_id=fact["customer_id"],
        schema_name="holdings_bot",
        schema=SCHEMA,
        system=SHARED_RULES + "\nYou are Holdings Bot. Summarise holdings. Do not declare eligibility or pitch a held product.",
        user=payload,
    )
