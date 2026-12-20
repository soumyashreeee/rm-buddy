"""Frozen demo clock. All ages and horizons use this instant."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30), name="IST")
ROOT = Path(__file__).resolve().parent.parent
CLOCK_PATH = ROOT / "config" / "clock.json"


def load_clock(path: Path | None = None) -> datetime:
    payload = json.loads((path or CLOCK_PATH).read_text(encoding="utf-8"))
    return parse_ist(payload["as_of"])


def parse_ist(value: str) -> datetime:
    text = value.strip()
    if text.endswith(" IST"):
        text = text[: -len(" IST")]
    for fmt in ("%d-%b-%Y %H:%M", "%d-%b-%Y"):
        try:
            parsed = datetime.strptime(text, fmt)
            return parsed.replace(tzinfo=IST)
        except ValueError:
            continue
    raise ValueError(f"unrecognised IST timestamp: {value}")


def parse_date(value: str):
    return parse_ist(value).date()
