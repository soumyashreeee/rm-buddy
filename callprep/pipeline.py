"""Code facts, Bot language, validation, and brief write-out."""

from __future__ import annotations

import json
from pathlib import Path

from callprep.approve import OUT_DIR, brief_path, load_approval
from callprep.bots import run_holdings, run_lead, run_offer, run_retention, run_service, run_spend
from callprep.engine import analyse_customer
from callprep.grok_client import GrokError
from callprep.validate import ValidationError, validate_brief


def build_brief(sources: dict, customer_id: str, client, out_dir: Path | None = None) -> dict:
    fact = analyse_customer(sources, customer_id)
    if not fact["listed"]:
        raise RuntimeError(f"{customer_id} is not on today's call list")

    specialists = {
        "spend": run_spend(client, fact),
        "holdings": run_holdings(client, fact),
        "service": run_service(client, fact),
        "retention": run_retention(client, fact),
        "offer": run_offer(client, fact),
    }
    brief = run_lead(client, fact, specialists)
    errors = validate_brief(brief, fact, specialists["retention"])
    if errors:
        try:
            brief = client.complete(
                bot="lead",
                customer_id=customer_id,
                schema_name="lead_brief",
                schema=__import__("callprep.bots.lead", fromlist=["SCHEMA"]).SCHEMA,
                system="Correct the brief JSON. Use only allow-listed numbers and code flags.",
                user={"previous": brief, "errors": errors, "evidence": fact["evidence"], "flags": fact["flags"]},
                correction="; ".join(errors),
            )
        except GrokError:
            brief = brief
        errors = validate_brief(brief, fact, specialists["retention"])
    dest_dir = out_dir or OUT_DIR
    if errors:
        rejected = dest_dir / "briefs" / f"{customer_id}.rejected.json"
        rejected.parent.mkdir(parents=True, exist_ok=True)
        rejected.write_text(json.dumps({"brief": brief, "errors": errors}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        raise ValidationError(errors)

    brief["approval_status"] = "pending"
    approval = load_approval(customer_id, dest_dir)
    path = brief_path(customer_id, dest_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(brief, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {
        "fact": fact,
        "specialists": specialists,
        "brief": brief,
        "approval": approval,
        "approval_status": (approval or {}).get("approval_status", "pending"),
    }
