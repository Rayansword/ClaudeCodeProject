import pytest
from cheme_brain.calc.base import CalcResult, ConstraintResult
from cheme_brain.verify.checker import check, VerifyResult


def _make_result(constraints):
    r = CalcResult()
    r.constraints = constraints
    return r


def test_all_pass():
    calc = _make_result([
        ConstraintResult("area_sanity", "PASS", 150.0, 2000.0, ""),
        ConstraintResult("lmtd_feasibility", "PASS", 30.0, 0.0, ""),
    ])
    vr = check(calc)
    assert vr.verdict == "PASS"
    assert vr.hard_stop is False


def test_single_fail():
    calc = _make_result([
        ConstraintResult("area_sanity", "FAIL", 2500.0, 2000.0, "Increase U"),
    ])
    vr = check(calc)
    assert vr.verdict == "FAIL"
    assert vr.hard_stop is False
    assert len(vr.redesign_hints) == 1


def test_hard_stop_overrides_fail():
    calc = _make_result([
        ConstraintResult("lmtd_feasibility", "HARD_STOP", -5.0, 0.0, "Temperature cross"),
        ConstraintResult("area_sanity", "FAIL", 2500.0, 2000.0, "Increase U"),
    ])
    vr = check(calc)
    assert vr.verdict == "HARD_STOP"
    assert vr.hard_stop is True


def test_no_constraints_is_pass():
    calc = _make_result([])
    vr = check(calc)
    assert vr.verdict == "PASS"


def test_redesign_hints_collected():
    calc = _make_result([
        ConstraintResult("c1", "FAIL", 10.0, 5.0, "Hint A"),
        ConstraintResult("c2", "FAIL", 20.0, 10.0, "Hint B"),
        ConstraintResult("c3", "PASS", 1.0, 5.0, ""),
    ])
    vr = check(calc)
    assert "Hint A" in vr.redesign_hints
    assert "Hint B" in vr.redesign_hints
    assert len(vr.redesign_hints) == 2  # PASS hints not included
