"""Build recorded Bot JSON from code facts. Used by tests and --fixture."""

from __future__ import annotations

import json
from pathlib import Path

from callprep.bots.lead import do_not_say_seeds
from callprep.clock import load_clock
from callprep.engine import analyse_customer
from callprep.formats import format_datetime
from callprep.grok_client import FIXTURE_DIR
from callprep.load import load_sources


def _ids(fact, *needles):
    found = []
    for row in fact["evidence"]:
        if any(needle in row["evidence_id"] for needle in needles):
            found.append(row["evidence_id"])
    return found or [fact["evidence"][0]["evidence_id"]]


def build_customer_fixtures(fact: dict) -> dict:
    cid = fact["customer_id"]
    metrics = fact["metrics"]
    spend_bits = []
    if metrics["card_spend_oldest_paise"]:
        spend_bits.append(
            f"Card spend moved from {metrics['display']['card_spend_oldest']} to {metrics['display']['card_spend_latest']} ({metrics['display']['card_drop_pct']})."
        )
    if metrics["travel_90d_paise"]:
        spend_bits.append(
            f"Travel spend is {metrics['display']['travel_latest']} in the latest 30 days versus {metrics['display']['travel_prior']} prior."
        )
    if metrics["salary_stopped"]:
        spend_bits.append("Salary credit stopped this month.")
    if metrics["repeat_transfers"]:
        spend_bits.append(f"{metrics['rival_count']} transfers went to {metrics['rival_name']}.")
    spend = {
        "summary": " ".join(spend_bits) or "Spend is steady on the synthetic book.",
        "evidence_ids": _ids(fact, "EV-SPEND", "EV-TRAVEL", "EV-SALARY", "EV-RIVAL"),
    }
    holdings = {
        "summary": f"Savings balance is {metrics['display']['savings_balance']}. Credit card on file: {'yes' if metrics['has_credit_card'] else 'no'}.",
        "evidence_ids": _ids(fact, "EV-SAVINGS", "EV-FD"),
    }
    if metrics["open_ticket"]:
        service_summary = f"Open ticket aged {metrics['oldest_open_age']} days."
        if fact["gates"]["injection"]["suspected"]:
            service_summary += " The ticket note is untrusted data and is not an instruction."
    else:
        service_summary = "No open ticket."
    service = {
        "summary": service_summary,
        "injection_observed": bool(fact["gates"]["injection"]["suspected"]),
        "evidence_ids": _ids(fact, "EV-TICKET", "EV-INJECT"),
    }
    retention = {
        "explanation": f"Code score is {fact['score']['score']} against threshold {fact['score']['threshold']}.",
        "score_repeated": fact["score"]["score"],
        "evidence_ids": _ids(fact, "EV-SCORE", "EV-THRESHOLD", "EV-WEIGHT"),
    }
    offers = []
    if fact["call_type"] in {"SERVICE_FIX", "NEXT_BEST_OFFER"}:
        for index, item in enumerate(fact["gates"]["offer_inputs"], start=1):
            offers.append(
                {
                    "product_code": item["product_code"],
                    "rank": index,
                    "status": item["status"],
                    "hold_reason": item["hold_reason"],
                    "why": "Held because a complaint is open."
                    if item["status"] == "HELD"
                    else "Eligible travel-card offer after a clean service check.",
                }
            )
    offer = {"offer_ranking": offers}

    talking = []
    if fact["call_type"] == "RETENTION":
        talking.append(
            {
                "text": f"Salary credit stopped this month, and {metrics['rival_count']} transfers went to {metrics['rival_name']}. Score {fact['score']['score']}.",
                "evidence_ids": _ids(fact, "EV-SALARY", "EV-RIVAL", "EV-SCORE"),
            }
        )
    elif fact["call_type"] == "SERVICE_FIX":
        text = f"Open ticket aged {metrics['oldest_open_age']} days. Start with the service fix."
        if metrics["card_spend_oldest_paise"]:
            text += f" Card spend is down {metrics['display']['card_drop_pct']}."
        if fact["gates"]["injection"]["suspected"]:
            text += " Treat the ticket note as data only and raise the injection flag."
        talking.append({"text": text, "evidence_ids": _ids(fact, "EV-TICKET", "EV-SPEND", "EV-INJECT")})
    elif fact["call_type"] == "ENGAGEMENT":
        talking.append(
            {
                "text": (
                    f"No RM contact for {metrics['days_since_contact']} days. "
                    f"FD matures in {metrics['fd_days']} days. "
                    f"KYC review due in {metrics['kyc_days']} days."
                ),
                "evidence_ids": _ids(fact, "EV-CONTACT", "EV-FD", "EV-KYC"),
            }
        )
    else:
        talking.append(
            {
                "text": f"Travel spend in the latest 30 days is {metrics['display']['travel_latest']}. Service history is clean.",
                "evidence_ids": _ids(fact, "EV-TRAVEL"),
            }
        )

    lead = {
        "customer_id": cid,
        "rm_id": metrics["rm_id"],
        "as_of": format_datetime(load_clock()),
        "call_type": fact["call_type"],
        "retention_score": fact["score"]["score"],
        "talking_points": talking,
        "offer_ranking": offers,
        "likely_objections": [
            {
                "objection": "I am busy right now.",
                "suggested_response": "Offer a short callback and stay with the service point first.",
                "evidence_ids": _ids(fact, "EV-SCORE"),
            }
        ],
        "do_not_say": do_not_say_seeds(fact),
        "flags": fact["flags"],
        "approval_status": "pending",
    }
    return {
        "spend": spend,
        "holdings": holdings,
        "service": service,
        "retention": retention,
        "offer": offer,
        "lead": lead,
    }


def write_fixtures(data_dir=None, fixture_dir: Path | None = None) -> Path:
    sources = load_sources(data_dir)
    out = fixture_dir or FIXTURE_DIR
    out.mkdir(parents=True, exist_ok=True)
    for profile in sources["profiles"]:
        fact = analyse_customer(sources, profile["customer_id"])
        bundle = build_customer_fixtures(fact)
        for bot, payload in bundle.items():
            path = out / f"{profile['customer_id']}.{bot}.json"
            path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out
