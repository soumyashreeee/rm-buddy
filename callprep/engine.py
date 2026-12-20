"""Assemble code facts for one customer or the daily list."""

from __future__ import annotations

from callprep.configload import load_gates
from callprep.evidence import allow_list, build_evidence
from callprep.gates import apply_gates
from callprep.metrics import customer_metrics
from callprep.ranking import call_type_for, rank_rows
from callprep.scoring import load_scoring, score_customer


def analyse_customer(sources: dict, customer_id: str) -> dict:
    gates_cfg = load_gates()
    scoring = load_scoring()
    metrics = customer_metrics(sources, customer_id, gates_cfg)
    score = score_customer(metrics, scoring)
    gates = apply_gates(metrics, sources["catalog"], gates_cfg)
    call_type = call_type_for(metrics, score, gates, gates_cfg)
    evidence = build_evidence(metrics, score, gates, sources["as_of"])
    flags = list(gates["flags"])
    if score["score"] >= score["threshold"]:
        flags.append("RETENTION_THRESHOLD")
    if metrics["no_contact_90_plus_days"]:
        flags.append("NO_CONTACT_90D")
    if metrics["fd_days"] is not None and 0 <= metrics["fd_days"] <= int(gates_cfg["fd_maturity_horizon_days"]):
        flags.append("FD_MATURITY")
    if 0 <= metrics["kyc_days"] <= int(gates_cfg["kyc_due_horizon_days"]):
        flags.append("KYC_DUE")
    # Preserve order, drop duplicates.
    seen = []
    for flag in flags:
        if flag not in seen:
            seen.append(flag)
    why = _why(metrics, score, call_type)
    return {
        "customer_id": customer_id,
        "metrics": metrics,
        "score": score,
        "gates": gates,
        "call_type": call_type,
        "evidence": evidence,
        "allow_list": sorted(allow_list(evidence)),
        "flags": seen,
        "why": why,
        "listed": bool(gates["listed"] and call_type),
    }


def analyse_book(sources: dict) -> list[dict]:
    rows = []
    for profile in sources["profiles"]:
        fact = analyse_customer(sources, profile["customer_id"])
        if fact["listed"]:
            rows.append(
                {
                    "customer_id": fact["customer_id"],
                    "call_type": fact["call_type"],
                    "score": fact["score"]["score"],
                    "why": fact["why"],
                    "flags": fact["flags"],
                }
            )
    return rank_rows(rows)


def _why(metrics: dict, score: dict, call_type: str | None) -> str:
    if call_type == "RETENTION":
        bits = []
        if metrics["salary_stopped"]:
            bits.append("salary credit stopped this month")
        if metrics["repeat_transfers"]:
            bits.append(f"{metrics['rival_count']} transfers to {metrics['rival_name']}")
        return "; ".join(bits) or "retention score at or above threshold"
    if call_type == "SERVICE_FIX":
        return f"open ticket aged {metrics['oldest_open_age']} days"
    if call_type == "ENGAGEMENT":
        bits = []
        if metrics["no_contact_90_plus_days"]:
            bits.append(f"no RM contact for {metrics['days_since_contact']} days")
        if metrics["fd_days"] is not None:
            bits.append(f"FD matures in {metrics['fd_days']} days")
        bits.append(f"KYC review due in {metrics['kyc_days']} days")
        return "; ".join(bits)
    if call_type == "NEXT_BEST_OFFER":
        return "eligible next-best offer after a clean service check"
    return "not listed"
