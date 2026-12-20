"""Load synthetic CSV/JSON sources."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from callprep.clock import load_clock, parse_date, parse_ist
from callprep.schemas import (
    CATALOG_FIELDS,
    CONTACT_FIELDS,
    HOLDING_FIELDS,
    PROFILE_FIELDS,
    TICKET_FIELDS,
    TRANSACTION_FIELDS,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


def _read_csv(path: Path, fields: list[str]) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        missing = [name for name in fields if name not in row]
        if missing:
            raise ValueError(f"{path.name} missing fields: {missing}")
    return rows


def _bool(value: str) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes"}


def load_sources(data_dir: Path | None = None) -> dict:
    base = data_dir or DATA_DIR
    as_of = load_clock()
    transactions = _read_csv(base / "transactions.csv", TRANSACTION_FIELDS)
    holdings = _read_csv(base / "product_holdings.csv", HOLDING_FIELDS)
    tickets = _read_csv(base / "service_tickets.csv", TICKET_FIELDS)
    profiles = _read_csv(base / "customer_profile.csv", PROFILE_FIELDS)
    contacts = _read_csv(base / "rm_contact_log.csv", CONTACT_FIELDS)
    catalog = _read_csv(base / "product_catalog.csv", CATALOG_FIELDS)

    for row in transactions:
        row["amount_paise"] = int(row["amount_paise"])
        row["posted_at_dt"] = parse_ist(row["posted_at"])
    for row in holdings:
        row["balance_paise"] = int(row["balance_paise"] or 0)
        row["credit_limit_paise"] = int(row["credit_limit_paise"]) if row["credit_limit_paise"] else None
        row["opened_on_d"] = parse_date(row["opened_on"])
        row["maturity_on_d"] = parse_date(row["maturity_on"]) if row["maturity_on"] else None
    for row in tickets:
        row["opened_at_dt"] = parse_ist(row["opened_at"])
        row["age_days"] = (as_of.date() - row["opened_at_dt"].date()).days
    for row in profiles:
        row["salaried"] = _bool(row["salaried"])
        row["age_years"] = int(row["age_years"])
        row["monthly_income_paise"] = int(row["monthly_income_paise"])
        row["kyc_review_due_on_d"] = parse_date(row["kyc_review_due_on"])
        row["call_consent"] = _bool(row["call_consent"])
        row["do_not_call"] = _bool(row["do_not_call"])
    for row in contacts:
        row["contacted_at_dt"] = parse_ist(row["contacted_at"])
    for row in catalog:
        row["min_age_years"] = int(row["min_age_years"])
        row["min_monthly_income_paise"] = int(row["min_monthly_income_paise"])
        row["requires_salaried"] = _bool(row["requires_salaried"])
        row["requires_kyc_current"] = _bool(row["requires_kyc_current"])
        row["forbids_existing_credit_card"] = _bool(row["forbids_existing_credit_card"])
        row["min_travel_spend_90d_paise"] = int(row["min_travel_spend_90d_paise"])
        row["offerable"] = _bool(row["offerable"])

    return {
        "as_of": as_of,
        "transactions": transactions,
        "holdings": holdings,
        "tickets": tickets,
        "profiles": profiles,
        "contacts": contacts,
        "catalog": catalog,
    }


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
