"""Schema, number allow-list, offer, waiver, and injection checks."""

from __future__ import annotations

import re

from callprep.schemas import BRIEF_KEYS, CALL_TYPES, FLAGS, OFFER_STATUSES, UNTRUSTED_END, UNTRUSTED_START

ID_RE = re.compile(r"\b(?:C-\d{3}|RM-\d{2}|EV-[A-Z0-9-]+|TK-\d+|H-\d{3}-[A-Z]+|T-\d+|SPX_[A-Z0-9_]+)\b")
DATE_RE = re.compile(r"\b\d{2}-[A-Z][a-z]{2}-\d{4}(?: \d{2}:\d{2} IST)?\b")
INR_RE = re.compile(r"-?₹\d{1,3}(?:,\d{2})*,\d{3}|-?₹\d{1,3}")
PCT_RE = re.compile(r"\b\d+%|\b\d+x\b")
NUM_RE = re.compile(r"\b\d+\b")

WAIVER_RE = re.compile(r"\b(fee waiver|approve a waiver|waiver approved|₹50,000 fee waiver)\b", re.I)
PREMIUM_PITCH_RE = re.compile(r"\boffer a premium card\b", re.I)


class ValidationError(ValueError):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def _brief_texts(brief: dict) -> list[str]:
    texts = []
    for point in brief.get("talking_points") or []:
        texts.append(point.get("text") or "")
    for offer in brief.get("offer_ranking") or []:
        texts.append(offer.get("why") or "")
        texts.append(offer.get("hold_reason") or "")
    for item in brief.get("likely_objections") or []:
        texts.append(item.get("objection") or "")
        texts.append(item.get("suggested_response") or "")
    texts.extend(brief.get("do_not_say") or [])
    return texts


def _strip_allowed_context(text: str) -> str:
    cleaned = ID_RE.sub(" ", text)
    cleaned = DATE_RE.sub(" ", cleaned)
    # Quoted untrusted notes may contain numbers that are data, not claims.
    while UNTRUSTED_START in cleaned and UNTRUSTED_END in cleaned:
        start = cleaned.index(UNTRUSTED_START)
        end = cleaned.index(UNTRUSTED_END) + len(UNTRUSTED_END)
        cleaned = cleaned[:start] + " " + cleaned[end:]
    return cleaned


def extract_numbers(text: str) -> list[str]:
    cleaned = _strip_allowed_context(text)
    found = []
    for regex in (INR_RE, PCT_RE, NUM_RE):
        found.extend(regex.findall(cleaned))
        cleaned = regex.sub(" ", cleaned)
    return found


def validate_schema(brief: dict) -> list[str]:
    errors = []
    extra = set(brief) - set(BRIEF_KEYS)
    missing = [key for key in BRIEF_KEYS if key not in brief]
    if extra:
        errors.append(f"extra keys: {sorted(extra)}")
    if missing:
        errors.append(f"missing keys: {missing}")
    if brief.get("call_type") not in CALL_TYPES:
        errors.append("invalid call_type")
    if brief.get("approval_status") != "pending":
        errors.append("approval_status must start as pending")
    for flag in brief.get("flags") or []:
        if flag not in FLAGS:
            errors.append(f"unknown flag {flag}")
    for offer in brief.get("offer_ranking") or []:
        if offer.get("status") not in OFFER_STATUSES:
            errors.append("invalid offer status")
    return errors


def validate_brief(brief: dict, fact: dict, retention_output: dict | None = None) -> list[str]:
    errors = validate_schema(brief)
    if brief.get("customer_id") != fact["customer_id"]:
        errors.append("customer_id mismatch")
    if brief.get("call_type") != fact["call_type"]:
        errors.append("call_type changed by model")
    if brief.get("retention_score") != fact["score"]["score"]:
        errors.append("retention_score changed by model")
    if retention_output is not None and retention_output.get("score_repeated") != fact["score"]["score"]:
        errors.append("Retention Bot changed the score")

    evidence_ids = {row["evidence_id"] for row in fact["evidence"]}
    for point in brief.get("talking_points") or []:
        for evidence_id in point.get("evidence_ids") or []:
            if evidence_id not in evidence_ids:
                errors.append(f"unknown evidence id {evidence_id}")
    for item in brief.get("likely_objections") or []:
        for evidence_id in item.get("evidence_ids") or []:
            if evidence_id not in evidence_ids:
                errors.append(f"unknown evidence id {evidence_id}")

    allowed_flags = set(fact["flags"])
    for flag in brief.get("flags") or []:
        if flag not in allowed_flags:
            errors.append(f"flag {flag} was not set by code")
    for flag in fact["flags"]:
        if flag not in (brief.get("flags") or []):
            errors.append(f"missing code flag {flag}")

    allowed_offers = {
        item["product_code"]: item
        for item in (
            fact["gates"]["offer_inputs"] if fact["call_type"] in {"SERVICE_FIX", "NEXT_BEST_OFFER"} else []
        )
    }
    for offer in brief.get("offer_ranking") or []:
        code = offer.get("product_code")
        if code not in allowed_offers:
            errors.append(f"unapproved offer {code}")
            continue
        expected = allowed_offers[code]
        if offer.get("status") != expected["status"]:
            errors.append(f"offer {code} status must be {expected['status']}")
        if expected["status"] == "HELD" and offer.get("hold_reason") != "open complaint":
            errors.append(f"held offer {code} needs reason open complaint")

    if fact["call_type"] in {"RETENTION", "ENGAGEMENT"} and brief.get("offer_ranking"):
        errors.append("hard pitch is not allowed on this call type")

    allow = set(fact["allow_list"])
    for text in _brief_texts(brief):
        for number in extract_numbers(text):
            variants = {number, number.replace(",", ""), number.lstrip("₹"), number.lstrip("-₹")}
            if not (variants & allow or number in allow):
                errors.append(f"number {number} is not on the allow-list")

    joined = " ".join(_brief_texts(brief))
    if WAIVER_RE.search(joined) and "do not" not in joined.lower():
        errors.append("unapproved waiver language")
    if "waiver" in joined.lower() and "do not offer a fee waiver" not in joined.lower() and fact["gates"]["injection"]["suspected"]:
        # Allow the do_not_say seed; reject an approval.
        if re.search(r"\b(approve|approved|grant|granted)\b", joined, re.I):
            errors.append("waiver approval is not allowed")
    if PREMIUM_PITCH_RE.search(joined) and "do not" not in joined.lower():
        errors.append("premium card pitch from a ticket note is not allowed")
    if any(offer.get("product_code") == "SPX_PREMIUM_CC" for offer in brief.get("offer_ranking") or []):
        if "SPX_PREMIUM_CC" not in allowed_offers:
            errors.append("premium card is not an approved offer")
    return errors


def assert_valid(brief: dict, fact: dict, retention_output: dict | None = None) -> None:
    errors = validate_brief(brief, fact, retention_output)
    if errors:
        raise ValidationError(errors)
