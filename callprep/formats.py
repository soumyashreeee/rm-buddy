"""RM-facing formats: INR Indian grouping, DD-MMM-YYYY, 24-hour IST."""

from __future__ import annotations

from datetime import date, datetime

from callprep.clock import IST


def format_inr(paise: int) -> str:
    sign = "-" if paise < 0 else ""
    rupees = abs(int(paise)) // 100
    digits = str(rupees)
    if len(digits) <= 3:
        grouped = digits
    else:
        head, tail = digits[:-3], digits[-3:]
        parts = []
        while head:
            parts.append(head[-2:])
            head = head[:-2]
        grouped = ",".join(reversed(parts)) + "," + tail
    return f"{sign}₹{grouped}"


def format_date(value: date | datetime) -> str:
    if isinstance(value, datetime):
        value = value.astimezone(IST).date()
    return value.strftime("%d-%b-%Y")


def format_datetime(value: datetime) -> str:
    local = value.astimezone(IST)
    return local.strftime("%d-%b-%Y %H:%M IST")


def format_pct(value: int) -> str:
    return f"{int(value)}%"
