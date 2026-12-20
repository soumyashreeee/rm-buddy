import json

import pytest

from callprep.approve import load_approval, record_decision
from tests.helpers import brief_for


@pytest.mark.parametrize(
    "decision,status",
    [("approve", "approved"), ("edit", "edit"), ("skip", "skipped")],
)
def test_each_rm_decision_is_stored(sources, tmp_path, decision, status):
    brief_for(sources, "C-003", tmp_path)
    record = record_decision("C-003", decision, "Demo RM Officer", out_dir=tmp_path)
    assert record["decision"] == decision
    assert record["by"] == "Demo RM Officer"
    assert record["approval_status"] == status
    stored = load_approval("C-003", out_dir=tmp_path)
    assert stored["decision"] == decision
    assert stored["by"] == "Demo RM Officer"
    brief = json.loads((tmp_path / "briefs" / "C-003.json").read_text(encoding="utf-8"))
    assert brief["approval_status"] == status
