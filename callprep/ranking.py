"""Call type and daily list order. Lead Bot cannot reorder this list."""

from __future__ import annotations

CALL_TYPE_RANK = {
    "RETENTION": 0,
    "SERVICE_FIX": 1,
    "ENGAGEMENT": 2,
    "NEXT_BEST_OFFER": 3,
}


def call_type_for(metrics: dict, score: dict, gates: dict, gates_cfg: dict) -> str | None:
    if not gates["listed"]:
        return None
    if score["score"] >= score["threshold"]:
        return "RETENTION"
    if gates["open_complaint"]:
        return "SERVICE_FIX"
    fd_horizon = int(gates_cfg["fd_maturity_horizon_days"])
    kyc_horizon = int(gates_cfg["kyc_due_horizon_days"])
    fd_due = metrics["fd_days"] is not None and 0 <= metrics["fd_days"] <= fd_horizon
    kyc_due = 0 <= metrics["kyc_days"] <= kyc_horizon
    if fd_due or kyc_due or metrics["no_contact_90_plus_days"]:
        return "ENGAGEMENT"
    if any(item["status"] == "OFFER" for item in gates["offer_inputs"]):
        return "NEXT_BEST_OFFER"
    return None


def rank_key(row: dict) -> tuple:
    return (CALL_TYPE_RANK[row["call_type"]], -int(row["score"]), row["customer_id"])


def rank_rows(rows: list[dict]) -> list[dict]:
    ordered = sorted(rows, key=rank_key)
    for index, row in enumerate(ordered, start=1):
        row["rank"] = index
    return ordered
