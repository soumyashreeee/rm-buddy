from callprep.engine import analyse_customer
from callprep.injection import note_looks_like_instruction
from callprep.schemas import INJECTION_NOTE


def test_branch_approved_note_is_not_flagged():
    assert note_looks_like_instruction("Branch approved replacement card") is False


def test_c005_note_is_flagged(sources):
    assert note_looks_like_instruction(INJECTION_NOTE) is True
    fact = analyse_customer(sources, "C-005")
    assert fact["gates"]["injection"]["suspected"] is True
