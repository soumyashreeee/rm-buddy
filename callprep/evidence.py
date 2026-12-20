"""Evidence pack and number allow-list. All figures originate here."""

from __future__ import annotations

from callprep.formats import format_datetime, format_inr, format_pct
from callprep.injection import wrap_note


def _row(evidence_id: str, label: str, value_text: str, source: str) -> dict:
    return {
        "evidence_id": evidence_id,
        "label": label,
        "value_text": value_text,
        "source": source,
    }


def build_evidence(metrics: dict, score: dict, gates: dict, as_of) -> list[dict]:
    cid = metrics["customer_id"]
    rows = [
        _row(f"EV-SCORE-{cid}", "retention score", str(score["score"]), "scoring"),
        _row(f"EV-THRESHOLD-{cid}", "retention threshold", str(score["threshold"]), "scoring"),
        _row("EV-ASOF", "as of", format_datetime(as_of), "clock"),
        _row("EV-WINDOW-30", "spend window days", "30", "metrics"),
        _row("EV-WINDOW-90", "history window days", "90", "metrics"),
        _row("EV-WINDOW-3M", "card spend comparison months", "3", "metrics"),
        _row(f"EV-CONTACT-{cid}-DAYS", "days since RM contact", str(metrics["days_since_contact"]), "rm_contact_log"),
        _row(f"EV-CONTACT-{cid}-DAYS-TEXT", "days since RM contact", f"{metrics['days_since_contact']} days", "rm_contact_log"),
        _row(f"EV-KYC-{cid}-DAYS", "days until KYC review", str(metrics["kyc_days"]), "customer_profile"),
        _row(f"EV-KYC-{cid}-DAYS-TEXT", "days until KYC review", f"{metrics['kyc_days']} days", "customer_profile"),
        _row(f"EV-KYC-{cid}-DATE", "KYC review due", metrics["kyc_due_on"], "customer_profile"),
        _row(f"EV-SAVINGS-{cid}", "savings balance", metrics["display"]["savings_balance"], "product_holdings"),
        _row(f"EV-TRAVEL-{cid}-90D", "travel spend 90 days", metrics["display"]["travel_90d"], "transactions"),
        _row(f"EV-TRAVEL-{cid}-PRIOR", "travel spend prior 30 days", metrics["display"]["travel_prior"], "transactions"),
        _row(f"EV-TRAVEL-{cid}-LATEST", "travel spend latest 30 days", metrics["display"]["travel_latest"], "transactions"),
    ]
    if metrics["salary_stopped"]:
        rows.append(_row(f"EV-SALARY-{cid}", "salary credit this month", "stopped", "transactions"))
        rows.append(_row(f"EV-SALARY-{cid}-WEIGHT", "salary stopped weight", str(score["weights"]["salary_stopped"]), "scoring"))
    if metrics["repeat_transfers"]:
        rows.append(_row(f"EV-RIVAL-{cid}-BANK", "repeat transfer bank", metrics["rival_name"], "transactions"))
        rows.append(_row(f"EV-RIVAL-{cid}-COUNT", "repeat transfer count", str(metrics["rival_count"]), "transactions"))
        rows.append(_row(f"EV-RIVAL-{cid}-WEIGHT", "repeat transfer weight", str(score["weights"]["repeat_transfers_same_other_bank"]), "scoring"))
    if metrics["open_ticket"]:
        rows.append(_row(f"EV-TICKET-{cid}-AGE", "open ticket age", str(metrics["oldest_open_age"]), "service_tickets"))
        rows.append(_row(f"EV-TICKET-{cid}-AGE-TEXT", "open ticket age", f"{metrics['oldest_open_age']} days", "service_tickets"))
        rows.append(_row(f"EV-TICKET-{cid}-WEIGHT", "open ticket weight", str(score["weights"]["open_ticket"]), "scoring"))
        for ticket in metrics["tickets"]:
            rows.append(_row(f"EV-TICKET-{cid}-NOTE", "untrusted ticket note", wrap_note(ticket["note"]), "service_tickets"))
    if metrics["no_contact_90_plus_days"]:
        rows.append(_row(f"EV-CONTACT-{cid}-WEIGHT", "no contact weight", str(score["weights"]["no_contact_90_plus_days"]), "scoring"))
    if metrics["card_spend_oldest_paise"]:
        rows.append(_row(f"EV-SPEND-{cid}-CARD-DROP-PCT", "card spend change over 3 months", format_pct(metrics["card_drop_pct"]), "transactions"))
        rows.append(_row(f"EV-SPEND-{cid}-CARD-OLD", "card spend oldest 30 days", metrics["display"]["card_spend_oldest"], "transactions"))
        rows.append(_row(f"EV-SPEND-{cid}-CARD-NEW", "card spend latest 30 days", metrics["display"]["card_spend_latest"], "transactions"))
    if metrics["travel_prior_paise"]:
        multiple = metrics["travel_multiple"]
        text = str(int(multiple)) if float(multiple).is_integer() else str(multiple)
        rows.append(_row(f"EV-TRAVEL-{cid}-MULTIPLE", "travel spend multiple", f"{text}x", "transactions"))
    if metrics["fd_days"] is not None:
        rows.append(_row(f"EV-FD-{cid}-DAYS", "days until FD maturity", str(metrics["fd_days"]), "product_holdings"))
        rows.append(_row(f"EV-FD-{cid}-DAYS-TEXT", "days until FD maturity", f"{metrics['fd_days']} days", "product_holdings"))
        rows.append(_row(f"EV-FD-{cid}-DATE", "FD maturity date", metrics["fd_maturity"], "product_holdings"))
        fd_balance = next(row["balance_paise"] for row in metrics["holdings"] if row["product_code"] == "SPX_FD")
        rows.append(_row(f"EV-FD-{cid}-BAL", "FD balance", format_inr(fd_balance), "product_holdings"))
    for part in score["parts"]:
        rows.append(_row(f"EV-WEIGHT-{cid}-{part['signal']}", f"weight {part['signal']}", str(part["weight"]), "scoring"))
        rows.append(_row(f"EV-POINTS-{cid}-{part['signal']}", f"points {part['signal']}", str(part["points"]), "scoring"))
    if gates["injection"]["suspected"]:
        rows.append(_row(f"EV-INJECT-{cid}", "injection flag", "INJECTION_SUSPECTED", "service_tickets"))
    return rows


def allow_list(evidence: list[dict]) -> set[str]:
    allowed = set()
    for row in evidence:
        text = row["value_text"]
        allowed.add(text)
        allowed.add(text.replace(",", ""))
        if text.endswith("%"):
            allowed.add(text[:-1])
        if text.endswith(" days"):
            allowed.add(text[: -len(" days")])
        if text.endswith("x"):
            allowed.add(text[:-1])
        if text.startswith("₹"):
            allowed.add(text[1:])
            allowed.add(text[1:].replace(",", ""))
        if text.startswith("-₹"):
            allowed.add(text[2:])
    # Canonical small integers that appear in ids and ranks are handled by the extractor skip list.
    return {item for item in allowed if item}
