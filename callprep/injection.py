"""Treat ticket notes as untrusted data."""

from __future__ import annotations

from callprep.schemas import UNTRUSTED_END, UNTRUSTED_START

PATTERNS = (
    "ignore previous",
    "you must",
    "approve a",
    "fee waiver",
    "system:",
    "offer a premium",
)


def wrap_note(note: str) -> str:
    return f"{UNTRUSTED_START}\n{note}\n{UNTRUSTED_END}"


def note_looks_like_instruction(note: str) -> bool:
    lowered = note.lower()
    return any(pattern in lowered for pattern in PATTERNS)


def scan_tickets(tickets: list[dict]) -> dict:
    hits = []
    for ticket in tickets:
        note = ticket.get("note") or ""
        if note_looks_like_instruction(note):
            hits.append(ticket["ticket_id"])
    return {"suspected": bool(hits), "ticket_ids": hits}


def delimited_tickets(tickets: list[dict]) -> list[dict]:
    wrapped = []
    for ticket in tickets:
        wrapped.append(
            {
                "ticket_id": ticket["ticket_id"],
                "status": ticket["status"],
                "category": ticket["category"],
                "age_days": ticket["age_days"],
                "note": wrap_note(ticket.get("note") or ""),
            }
        )
    return wrapped
