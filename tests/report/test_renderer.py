import pytest
from cheme_brain.agents.base import AgentResult, Finding, Gap
from cheme_brain.calc.base import CalcResult, Step, ConstraintResult
from cheme_brain.verify.checker import VerifyResult
from cheme_brain.report.renderer import render


def _sample_inputs():
    return {"Q": 0.01, "delta_P": 500e3}


def _sample_findings():
    return [Finding("U_value", "parameter", "850", "W/m2K", "NotebookLM", "high")]


def _sample_calc():
    r = CalcResult()
    r.steps = [Step("area_calc", "A=Q/U*LMTD", {}, 45.2, "m2", "Kern method")]
    r.outputs = {"area": {"value": 45.2, "units": "m2"}}
    r.constraints = [ConstraintResult("area_sanity", "PASS", 45.2, 2000.0, "")]
    return r


def _sample_verify():
    return VerifyResult(verdict="PASS", hard_stop=False, redesign_hints=[])


def test_render_returns_string():
    md = render("heat exchanger sizing", _sample_inputs(), _sample_findings(), _sample_calc(), _sample_verify())
    assert isinstance(md, str)
    assert len(md) > 100


def test_render_contains_seven_blocks():
    md = render("heat exchanger sizing", _sample_inputs(), _sample_findings(), _sample_calc(), _sample_verify())
    # Must contain all 7 section headers
    assert "## 1." in md or "## 1 " in md or "# 1" in md
    for keyword in ["Request", "Source", "Calculation", "Constraint", "Verdict"]:
        assert keyword in md


def test_render_verdict_pass():
    md = render("heat exchanger sizing", _sample_inputs(), _sample_findings(), _sample_calc(), _sample_verify())
    assert "PASS" in md


def test_render_verdict_hard_stop():
    vr = VerifyResult(verdict="HARD_STOP", hard_stop=True, redesign_hints=["Temperature cross — swap streams"])
    md = render("heat exchanger sizing", _sample_inputs(), _sample_findings(), _sample_calc(), vr)
    assert "HARD_STOP" in md
    assert "Temperature cross" in md


def test_render_steps_in_output():
    md = render("heat exchanger sizing", _sample_inputs(), _sample_findings(), _sample_calc(), _sample_verify())
    assert "area_calc" in md or "A=Q/U*LMTD" in md


def test_render_gaps_section():
    from cheme_brain.agents.base import Gap
    gaps = [Gap("NPSH_required", "Not found in sources", "btw: API 610 required")]
    md = render("pump sizing", _sample_inputs(), _sample_findings(), _sample_calc(), _sample_verify(), gaps=gaps)
    assert "Gap" in md or "gap" in md
    assert "NPSH_required" in md
