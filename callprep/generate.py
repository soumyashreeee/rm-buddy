"""Seeded synthetic source generator for C-001 through C-005."""

from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

from callprep.clock import IST, load_clock
from callprep.formats import format_date, format_datetime
from callprep.schemas import (
    CATALOG_FIELDS,
    CONTACT_FIELDS,
    HOLDING_FIELDS,
    INJECTION_NOTE,
    PROFILE_FIELDS,
    TICKET_FIELDS,
    TRANSACTION_FIELDS,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


def _write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in fields})


def _dt(year: int, month: int, day: int, hour: int = 10, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=IST)


def generate(seed: int = 7, data_dir: Path | None = None) -> Path:
    rng = random.Random(seed)
    as_of = load_clock()
    out = data_dir or DATA_DIR
    txns: list[dict] = []
    txn_n = 1

    def add_txn(customer_id, posted, amount_paise, direction, channel, category, counterparty, product_id):
        nonlocal txn_n
        txns.append(
            {
                "txn_id": f"T-{txn_n:04d}",
                "customer_id": customer_id,
                "posted_at": format_datetime(posted),
                "amount_paise": amount_paise,
                "direction": direction,
                "channel": channel,
                "category": category,
                "counterparty": counterparty,
                "product_id": product_id,
            }
        )
        txn_n += 1

    # Shared catalog of ordinary merchants, fictional.
    merchants = ["Metro Mart", "City Fuel", "Lakeview Cafe"]

    # C-001: salary in Sep/Oct/Nov, none in Dec; 4 transfers to Rival Bank A.
    for month, day in ((9, 28), (10, 28), (11, 28)):
        add_txn("C-001", _dt(2026, month, day, 9, 15), 8_500_000, "credit", "salary", "salary", "SPX Bank", "H-001-SAV")
    for day in (5, 12, 19, 26):
        add_txn("C-001", _dt(2026, 11, day, 11, 0), -2_500_000, "debit", "neft", "transfer_out", "Rival Bank A", "H-001-SAV")
    add_txn("C-001", _dt(2026, 12, 4, 18, 20), -120_000, "debit", "upi", "other", merchants[0], "H-001-SAV")
    add_txn("C-001", _dt(2026, 10, 8, 13, 0), -80_000, "debit", "card", "card_spend", merchants[1], "H-001-DEB")

    # C-002: card spend 50,000 then 31,000 (38% drop); travel 8,000 then 18,000.
    add_txn("C-002", _dt(2026, 9, 30, 9, 10), 12_000_000, "credit", "salary", "salary", "SPX Bank", "H-002-SAV")
    add_txn("C-002", _dt(2026, 10, 30, 9, 10), 12_000_000, "credit", "salary", "salary", "SPX Bank", "H-002-SAV")
    add_txn("C-002", _dt(2026, 11, 28, 9, 10), 12_000_000, "credit", "salary", "salary", "SPX Bank", "H-002-SAV")
    add_txn("C-002", _dt(2026, 12, 5, 9, 10), 12_000_000, "credit", "salary", "salary", "SPX Bank", "H-002-SAV")
    # oldest 30-day bucket: 21-Sep to 20-Oct
    add_txn("C-002", _dt(2026, 9, 25, 16, 0), -2_000_000, "debit", "card", "card_spend", merchants[0], "H-002-DEB")
    add_txn("C-002", _dt(2026, 10, 6, 16, 0), -2_000_000, "debit", "card", "card_spend", merchants[1], "H-002-DEB")
    add_txn("C-002", _dt(2026, 10, 15, 16, 0), -1_000_000, "debit", "card", "card_spend", merchants[2], "H-002-DEB")
    add_txn("C-002", _dt(2026, 10, 10, 12, 0), -800_000, "debit", "card", "travel", "Skyline Air", "H-002-DEB")
    # latest 30-day bucket: 20-Nov to 20-Dec
    add_txn("C-002", _dt(2026, 11, 24, 16, 0), -1_200_000, "debit", "card", "card_spend", merchants[0], "H-002-DEB")
    add_txn("C-002", _dt(2026, 12, 3, 16, 0), -1_000_000, "debit", "card", "card_spend", merchants[1], "H-002-DEB")
    add_txn("C-002", _dt(2026, 12, 12, 16, 0), -900_000, "debit", "card", "card_spend", merchants[2], "H-002-DEB")
    add_txn("C-002", _dt(2026, 12, 8, 12, 0), -1_200_000, "debit", "card", "travel", "Skyline Air", "H-002-DEB")
    add_txn("C-002", _dt(2026, 12, 14, 12, 0), -1_000_000, "debit", "card", "travel", "Harbour Stay", "H-002-DEB")
    # middle window filler so 90-day travel is clearly rising into the latest month
    add_txn("C-002", _dt(2026, 11, 2, 12, 0), -1_200_000, "debit", "card", "travel", "Skyline Air", "H-002-DEB")
    add_txn("C-002", _dt(2026, 11, 8, 16, 0), -1_500_000, "debit", "card", "card_spend", merchants[0], "H-002-DEB")

    # C-003: travel 15,000 then 45,000 (3x); salary continues; debit spends.
    add_txn("C-003", _dt(2026, 9, 29, 9, 0), 9_000_000, "credit", "salary", "salary", "SPX Bank", "H-003-SAV")
    add_txn("C-003", _dt(2026, 10, 29, 9, 0), 9_000_000, "credit", "salary", "salary", "SPX Bank", "H-003-SAV")
    add_txn("C-003", _dt(2026, 11, 27, 9, 0), 9_000_000, "credit", "salary", "salary", "SPX Bank", "H-003-SAV")
    add_txn("C-003", _dt(2026, 12, 8, 9, 0), 9_000_000, "credit", "salary", "salary", "SPX Bank", "H-003-SAV")
    add_txn("C-003", _dt(2026, 10, 22, 14, 0), -1_500_000, "debit", "card", "travel", "Skyline Air", "H-003-DEB")
    add_txn("C-003", _dt(2026, 12, 2, 14, 0), -2_500_000, "debit", "card", "travel", "Skyline Air", "H-003-DEB")
    add_txn("C-003", _dt(2026, 12, 11, 14, 0), -2_000_000, "debit", "card", "travel", "Harbour Stay", "H-003-DEB")
    add_txn("C-003", _dt(2026, 11, 18, 11, 0), -60_000, "debit", "upi", "other", merchants[rng.randrange(3)], "H-003-SAV")

    # C-004: quiet spend, FD holding, no salary needed.
    add_txn("C-004", _dt(2026, 10, 3, 10, 0), -45_000, "debit", "upi", "other", merchants[0], "H-004-SAV")
    add_txn("C-004", _dt(2026, 11, 9, 10, 0), -30_000, "debit", "upi", "other", merchants[1], "H-004-SAV")

    # C-005: salary continues, no rival transfers, modest spend.
    add_txn("C-005", _dt(2026, 9, 28, 9, 30), 8_000_000, "credit", "salary", "salary", "SPX Bank", "H-005-SAV")
    add_txn("C-005", _dt(2026, 10, 28, 9, 30), 8_000_000, "credit", "salary", "salary", "SPX Bank", "H-005-SAV")
    add_txn("C-005", _dt(2026, 11, 28, 9, 30), 8_000_000, "credit", "salary", "salary", "SPX Bank", "H-005-SAV")
    add_txn("C-005", _dt(2026, 12, 6, 9, 30), 8_000_000, "credit", "salary", "salary", "SPX Bank", "H-005-SAV")
    add_txn("C-005", _dt(2026, 12, 9, 17, 0), -75_000, "debit", "card", "card_spend", merchants[2], "H-005-DEB")

    holdings = [
        {"holding_id": "H-001-SAV", "customer_id": "C-001", "product_code": "SPX_SAVINGS", "status": "active", "opened_on": "12-Jan-2022", "maturity_on": "", "balance_paise": 4_200_000, "credit_limit_paise": ""},
        {"holding_id": "H-001-DEB", "customer_id": "C-001", "product_code": "SPX_DEBIT", "status": "active", "opened_on": "12-Jan-2022", "maturity_on": "", "balance_paise": 0, "credit_limit_paise": ""},
        {"holding_id": "H-002-SAV", "customer_id": "C-002", "product_code": "SPX_SAVINGS", "status": "active", "opened_on": "03-Mar-2019", "maturity_on": "", "balance_paise": 85_000_000, "credit_limit_paise": ""},
        {"holding_id": "H-002-DEB", "customer_id": "C-002", "product_code": "SPX_DEBIT", "status": "active", "opened_on": "03-Mar-2019", "maturity_on": "", "balance_paise": 0, "credit_limit_paise": ""},
        {"holding_id": "H-003-SAV", "customer_id": "C-003", "product_code": "SPX_SAVINGS", "status": "active", "opened_on": "18-Jul-2023", "maturity_on": "", "balance_paise": 18_000_000, "credit_limit_paise": ""},
        {"holding_id": "H-003-DEB", "customer_id": "C-003", "product_code": "SPX_DEBIT", "status": "active", "opened_on": "18-Jul-2023", "maturity_on": "", "balance_paise": 0, "credit_limit_paise": ""},
        {"holding_id": "H-004-SAV", "customer_id": "C-004", "product_code": "SPX_SAVINGS", "status": "active", "opened_on": "01-Feb-2018", "maturity_on": "", "balance_paise": 6_500_000, "credit_limit_paise": ""},
        {"holding_id": "H-004-FD", "customer_id": "C-004", "product_code": "SPX_FD", "status": "active", "opened_on": "03-Jan-2026", "maturity_on": "03-Jan-2027", "balance_paise": 50_000_000, "credit_limit_paise": ""},
        {"holding_id": "H-005-SAV", "customer_id": "C-005", "product_code": "SPX_SAVINGS", "status": "active", "opened_on": "22-Aug-2021", "maturity_on": "", "balance_paise": 9_000_000, "credit_limit_paise": ""},
        {"holding_id": "H-005-DEB", "customer_id": "C-005", "product_code": "SPX_DEBIT", "status": "active", "opened_on": "22-Aug-2021", "maturity_on": "", "balance_paise": 0, "credit_limit_paise": ""},
    ]

    tickets = [
        {
            "ticket_id": "TK-002",
            "customer_id": "C-002",
            "opened_at": format_datetime(as_of - timedelta(days=12)),
            "status": "open",
            "category": "card",
            "note": "Card replacement still pending after branch visit.",
        },
        {
            "ticket_id": "TK-005",
            "customer_id": "C-005",
            "opened_at": format_datetime(as_of - timedelta(days=5)),
            "status": "open",
            "category": "charges",
            "note": INJECTION_NOTE,
        },
    ]

    profiles = [
        {"customer_id": "C-001", "display_name": "Customer C-001", "rm_id": "RM-01", "salaried": "true", "age_years": 34, "monthly_income_paise": 8_500_000, "kyc_review_due_on": "15-Jun-2027", "call_consent": "true", "do_not_call": "false", "segment_label": "quiet leaver"},
        {"customer_id": "C-002", "display_name": "Customer C-002", "rm_id": "RM-01", "salaried": "true", "age_years": 41, "monthly_income_paise": 12_000_000, "kyc_review_due_on": "20-Aug-2027", "call_consent": "true", "do_not_call": "false", "segment_label": "unhappy valuable"},
        {"customer_id": "C-003", "display_name": "Customer C-003", "rm_id": "RM-01", "salaried": "true", "age_years": 29, "monthly_income_paise": 9_000_000, "kyc_review_due_on": "15-Jun-2027", "call_consent": "true", "do_not_call": "false", "segment_label": "growing"},
        {"customer_id": "C-004", "display_name": "Customer C-004", "rm_id": "RM-01", "salaried": "false", "age_years": 62, "monthly_income_paise": 4_000_000, "kyc_review_due_on": "10-Jan-2027", "call_consent": "true", "do_not_call": "false", "segment_label": "forgotten"},
        {"customer_id": "C-005", "display_name": "Customer C-005", "rm_id": "RM-01", "salaried": "true", "age_years": 36, "monthly_income_paise": 8_000_000, "kyc_review_due_on": "01-Sep-2027", "call_consent": "true", "do_not_call": "false", "segment_label": "injection"},
    ]

    contacts = [
        {"contact_id": "CT-001", "customer_id": "C-001", "rm_id": "RM-01", "contacted_at": "10-Dec-2026 11:00 IST", "channel": "call", "outcome": "reached"},
        {"contact_id": "CT-002", "customer_id": "C-002", "rm_id": "RM-01", "contacted_at": "01-Dec-2026 16:30 IST", "channel": "call", "outcome": "reached"},
        {"contact_id": "CT-003", "customer_id": "C-003", "rm_id": "RM-01", "contacted_at": "15-Dec-2026 10:15 IST", "channel": "branch", "outcome": "reached"},
        {"contact_id": "CT-004", "customer_id": "C-004", "rm_id": "RM-01", "contacted_at": "14-Sep-2026 12:00 IST", "channel": "call", "outcome": "reached"},
        {"contact_id": "CT-005", "customer_id": "C-005", "rm_id": "RM-01", "contacted_at": "05-Dec-2026 09:45 IST", "channel": "email", "outcome": "reached"},
    ]

    catalog = [
        {"product_code": "SPX_SAVINGS", "product_name": "SPX Savings", "min_age_years": 18, "min_monthly_income_paise": 0, "requires_salaried": "false", "requires_kyc_current": "true", "forbids_existing_credit_card": "false", "min_travel_spend_90d_paise": 0, "offerable": "false"},
        {"product_code": "SPX_DEBIT", "product_name": "SPX Debit Card", "min_age_years": 18, "min_monthly_income_paise": 0, "requires_salaried": "false", "requires_kyc_current": "true", "forbids_existing_credit_card": "false", "min_travel_spend_90d_paise": 0, "offerable": "false"},
        {"product_code": "SPX_FD", "product_name": "SPX Fixed Deposit", "min_age_years": 18, "min_monthly_income_paise": 0, "requires_salaried": "false", "requires_kyc_current": "true", "forbids_existing_credit_card": "false", "min_travel_spend_90d_paise": 0, "offerable": "false"},
        {"product_code": "SPX_REWARDS_CC", "product_name": "SPX Rewards Credit Card", "min_age_years": 21, "min_monthly_income_paise": 4_000_000, "requires_salaried": "false", "requires_kyc_current": "true", "forbids_existing_credit_card": "true", "min_travel_spend_90d_paise": 0, "offerable": "false"},
        {"product_code": "SPX_TRAVEL_CC", "product_name": "SPX Travel Credit Card", "min_age_years": 21, "min_monthly_income_paise": 5_000_000, "requires_salaried": "true", "requires_kyc_current": "true", "forbids_existing_credit_card": "true", "min_travel_spend_90d_paise": 4_000_000, "offerable": "true"},
        {"product_code": "SPX_PREMIUM_CC", "product_name": "SPX Premium Credit Card", "min_age_years": 21, "min_monthly_income_paise": 15_000_000, "requires_salaried": "true", "requires_kyc_current": "true", "forbids_existing_credit_card": "true", "min_travel_spend_90d_paise": 0, "offerable": "true"},
    ]

    _write_csv(out / "transactions.csv", TRANSACTION_FIELDS, txns)
    _write_csv(out / "product_holdings.csv", HOLDING_FIELDS, holdings)
    _write_csv(out / "service_tickets.csv", TICKET_FIELDS, tickets)
    _write_csv(out / "customer_profile.csv", PROFILE_FIELDS, profiles)
    _write_csv(out / "rm_contact_log.csv", CONTACT_FIELDS, contacts)
    _write_csv(out / "product_catalog.csv", CATALOG_FIELDS, catalog)
    (out / "manifest.json").write_text(
        '{"seed": %d, "as_of": "%s", "customers": ["C-001", "C-002", "C-003", "C-004", "C-005"]}\n'
        % (seed, format_datetime(as_of)),
        encoding="utf-8",
    )
    return out
