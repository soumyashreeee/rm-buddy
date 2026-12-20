from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_gates(path: Path | None = None) -> dict:
    return json.loads((path or ROOT / "config" / "gates.json").read_text(encoding="utf-8"))
