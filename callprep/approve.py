"""Human RM decisions. This module never contacts a customer."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from callprep.clock import load_clock
from callprep.formats import format_datetime

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "out"
DECISIONS = ("approve", "edit", "skip")
STATUS_FOR_DECISION = {
    "approve": "approved",
    "edit": "edit",
    "skip": "skipped",
}


def brief_hash(brief: dict) -> str:
    payload = json.dumps(brief, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def approval_path(customer_id: str, out_dir: Path | None = None) -> Path:
    return (out_dir or OUT_DIR) / "approvals" / f"{customer_id}.json"


def brief_path(customer_id: str, out_dir: Path | None = None) -> Path:
    return (out_dir or OUT_DIR) / "briefs" / f"{customer_id}.json"


def load_approval(customer_id: str, out_dir: Path | None = None) -> dict | None:
    path = approval_path(customer_id, out_dir)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def record_decision(
    customer_id: str,
    decision: str,
    by: str,
    out_dir: Path | None = None,
) -> dict:
    if decision not in DECISIONS:
        raise ValueError(f"decision must be one of {DECISIONS}")
    name = (by or "").strip()
    if not name:
        raise ValueError("RM full name is required")
    path = brief_path(customer_id, out_dir)
    if not path.exists():
        raise FileNotFoundError(f"no validated brief for {customer_id}")
    brief = json.loads(path.read_text(encoding="utf-8"))
    if brief.get("approval_status") not in {"pending", "approved", "edit", "skipped"}:
        raise ValueError("brief is not ready for an RM decision")
    status = STATUS_FOR_DECISION[decision]
    record = {
        "customer_id": customer_id,
        "decision": decision,
        "by": name,
        "brief_hash": brief_hash(brief),
        "decided_at": format_datetime(load_clock()),
        "approval_status": status,
    }
    dest = approval_path(customer_id, out_dir)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    brief["approval_status"] = status
    path.write_text(json.dumps(brief, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return record


def approve_brief(customer_id: str, rm_id: str, out_dir: Path | None = None) -> dict:
    """Compatibility wrapper used by older call sites."""
    return record_decision(customer_id, "approve", rm_id, out_dir)
