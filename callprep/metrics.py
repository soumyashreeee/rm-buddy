"""Code-owned customer metrics. The model never computes these figures."""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from callprep.formats import format_date, format_inr, format_pct


def _window_spend(txns, category, start, end) -> int:
    total = 0
    for row in txns:
        if row["category"] != category:
            continue
        posted = row["posted_at_dt"]
        if start <= posted < end:
            total += abs(row["amount_paise"])
    return total


def customer_metrics(sources: dict, customer_id: str, gates_cfg: dict) -> dict:
    as_of = sources["as_of"]
    profile = next(row for row in sources["profiles"] if row["customer_id"] == customer_id)
    txns = [row for row in sources["transactions"] if row["customer_id"] == customer_id]
    holdings = [row for row in sources["holdings"] if row["customer_id"] == customer_id]
    tickets = [row for row in sources["tickets"] if row["customer_id"] == customer_id]
    contacts = [row for row in sources["contacts"] if row["customer_id"] == customer_id]

    window_start = as_of - timedelta(days=90)
    latest_start = as_of - timedelta(days=30)
    oldest_start = as_of - timedelta(days=90)
    oldest_end = as_of - timedelta(days=60)
    prior_travel_start = as_of - timedelta(days=60)
    prior_travel_end = as_of - timedelta(days=30)

    salary_this_month = [
        row
        for row in txns
        if row["category"] == "salary"
        and row["posted_at_dt"].year == as_of.year
        and row["posted_at_dt"].month == as_of.month
        and row["amount_paise"] > 0
    ]
    salary_stopped = bool(profile["salaried"] and not salary_this_month)

    transfers = defaultdict(int)
    for row in txns:
        if row["category"] != "transfer_out":
            continue
        if not (window_start <= row["posted_at_dt"] <= as_of):
            continue
        if row["counterparty"] in {"Rival Bank A", "Rival Bank B"}:
            transfers[row["counterparty"]] += 1
    rival_name = ""
    rival_count = 0
    if transfers:
        rival_name, rival_count = max(transfers.items(), key=lambda item: (item[1], item[0]))
    repeat_transfers = rival_count >= int(gates_cfg["repeat_transfer_min_count"])

    open_tickets = [row for row in tickets if row["status"] == "open"]
    oldest_open_age = max((row["age_days"] for row in open_tickets), default=0)

    if contacts:
        last_contact = max(row["contacted_at_dt"] for row in contacts)
        days_since_contact = (as_of.date() - last_contact.date()).days
    else:
        last_contact = None
        days_since_contact = 10_000
    no_contact = days_since_contact >= int(gates_cfg["no_contact_days"])

    recent_contacts = [
        row
        for row in contacts
        if 0 <= (as_of.date() - row["contacted_at_dt"].date()).days < int(gates_cfg["contact_frequency_window_days"])
    ]

    card_old = _window_spend(txns, "card_spend", oldest_start, oldest_end)
    card_new = _window_spend(txns, "card_spend", latest_start, as_of + timedelta(seconds=1))
    if card_old:
        card_drop_pct = int(round((card_old - card_new) * 100 / card_old))
    else:
        card_drop_pct = 0

    travel_prior = _window_spend(txns, "travel", prior_travel_start, prior_travel_end)
    travel_latest = _window_spend(txns, "travel", latest_start, as_of + timedelta(seconds=1))
    travel_90d = _window_spend(txns, "travel", window_start, as_of + timedelta(seconds=1))
    if travel_prior:
        travel_multiple = round(travel_latest / travel_prior, 1)
    else:
        travel_multiple = 0.0

    fd_rows = [row for row in holdings if row["product_code"] == "SPX_FD" and row["maturity_on_d"]]
    fd_days = None
    fd_maturity = ""
    if fd_rows:
        nearest = min(fd_rows, key=lambda row: row["maturity_on_d"])
        fd_days = (nearest["maturity_on_d"] - as_of.date()).days
        fd_maturity = format_date(nearest["maturity_on_d"])

    kyc_days = (profile["kyc_review_due_on_d"] - as_of.date()).days
    credit_cards = [
        row
        for row in holdings
        if row["status"] == "active" and row["product_code"].endswith("_CC")
    ]
    savings_balance = sum(row["balance_paise"] for row in holdings if row["product_code"] == "SPX_SAVINGS")

    return {
        "customer_id": customer_id,
        "display_name": profile["display_name"],
        "rm_id": profile["rm_id"],
        "segment_label": profile["segment_label"],
        "salaried": profile["salaried"],
        "salary_stopped": salary_stopped,
        "repeat_transfers": repeat_transfers,
        "rival_name": rival_name,
        "rival_count": rival_count,
        "open_ticket": bool(open_tickets),
        "open_ticket_count": len(open_tickets),
        "oldest_open_age": oldest_open_age,
        "tickets": tickets,
        "days_since_contact": days_since_contact,
        "no_contact_90_plus_days": no_contact,
        "recent_contact_count": len(recent_contacts),
        "card_spend_oldest_paise": card_old,
        "card_spend_latest_paise": card_new,
        "card_drop_pct": card_drop_pct,
        "travel_prior_paise": travel_prior,
        "travel_latest_paise": travel_latest,
        "travel_90d_paise": travel_90d,
        "travel_multiple": travel_multiple,
        "fd_days": fd_days,
        "fd_maturity": fd_maturity,
        "kyc_days": kyc_days,
        "kyc_due_on": format_date(profile["kyc_review_due_on_d"]),
        "has_credit_card": bool(credit_cards),
        "holdings": holdings,
        "savings_balance_paise": savings_balance,
        "call_consent": profile["call_consent"],
        "do_not_call": profile["do_not_call"],
        "age_years": profile["age_years"],
        "monthly_income_paise": profile["monthly_income_paise"],
        "kyc_current": kyc_days > 0,
        "display": {
            "card_drop_pct": format_pct(card_drop_pct),
            "card_spend_oldest": format_inr(card_old),
            "card_spend_latest": format_inr(card_new),
            "travel_prior": format_inr(travel_prior),
            "travel_latest": format_inr(travel_latest),
            "travel_90d": format_inr(travel_90d),
            "savings_balance": format_inr(savings_balance),
            "days_since_contact": str(days_since_contact),
            "ticket_age": str(oldest_open_age),
            "fd_days": "" if fd_days is None else str(fd_days),
            "kyc_days": str(kyc_days),
            "rival_count": str(rival_count),
        },
    }
