"""Transparent weighted retention score. Weights live in config."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCORING_PATH = ROOT / "config" / "scoring.json"

SIGNAL_KEYS = (
    "salary_stopped",
    "repeat_transfers_same_other_bank",
    "open_ticket",
    "no_contact_90_plus_days",
)


def load_scoring(path: Path | None = None) -> dict:
    return json.loads((path or SCORING_PATH).read_text(encoding="utf-8"))


def signals_from_metrics(metrics: dict) -> dict:
    return {
        "salary_stopped": bool(metrics["salary_stopped"]),
        "repeat_transfers_same_other_bank": bool(metrics["repeat_transfers"]),
        "open_ticket": bool(metrics["open_ticket"]),
        "no_contact_90_plus_days": bool(metrics["no_contact_90_plus_days"]),
    }


def score_customer(metrics: dict, scoring: dict | None = None) -> dict:
    cfg = scoring or load_scoring()
    signals = signals_from_metrics(metrics)
    parts = []
    total = 0
    for key in SIGNAL_KEYS:
        weight = int(cfg["weights"][key])
        fired = signals[key]
        if fired:
            total += weight
        parts.append({"signal": key, "fired": fired, "weight": weight, "points": weight if fired else 0})
    return {
        "score": total,
        "threshold": int(cfg["threshold"]),
        "signals": signals,
        "parts": parts,
        "weights": {key: int(cfg["weights"][key]) for key in SIGNAL_KEYS},
    }
