"""Human RM approval. This module never contacts a customer."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from callprep.clock import load_clock
from callprep.formats import format_datetime

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "out"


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


def approve_brief(customer_id: str, rm_id: str, out_dir: Path | None = None) -> dict:
    path = brief_path(customer_id, out_dir)
    if not path.exists():
        raise FileNotFoundError(f"no validated brief for {customer_id}")
    brief = json.loads(path.read_text(encoding="utf-8"))
    if brief.get("approval_status") not in {"pending", "approved"}:
        raise ValueError("brief is not approvable")
    record = {
        "customer_id": customer_id,
        "rm_id": rm_id,
        "brief_hash": brief_hash(brief),
        "approved_at": format_datetime(load_clock()),
        "approval_status": "approved",
    }
    dest = approval_path(customer_id, out_dir)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    brief["approval_status"] = "approved"
    path.write_text(json.dumps(brief, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return record
