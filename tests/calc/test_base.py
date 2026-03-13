from cheme_brain.calc.base import Step, ConstraintResult, CalcResult

def test_step_has_required_fields():
    s = Step(
        name="Log Mean Temperature Difference",
        equation="LMTD = (dT1 - dT2) / ln(dT1/dT2)",
        variables={"dT1": {"value": 42.5, "units": "°C", "description": "Hot-end temp diff"},
                   "dT2": {"value": 18.3, "units": "°C", "description": "Cold-end temp diff"},
                   "LMTD": {"value": 28.7, "units": "°C", "description": "Log mean ΔT"}},
        result=28.7,
        units="°C",
        reference="Kern (1950) Process Heat Transfer, Ch. 3"
    )
    assert s.name == "Log Mean Temperature Difference"
    assert s.result == 28.7

def test_constraint_pass():
    c = ConstraintResult(name="Reynolds number", status="pass", actual=15000.0, limit=10000.0, redesign_hint="")
    assert c.status == "pass"

def test_constraint_fail_has_hint():
    c = ConstraintResult(name="U_overall", status="fail", actual=400.0, limit=600.0,
                         redesign_hint="Increase tube count or reduce tube pitch")
    assert c.status == "fail"
    assert "tube count" in c.redesign_hint

def test_constraint_hard_stop():
    c = ConstraintResult(name="wall_thickness", status="hard_stop", actual=-0.5, limit=2.0,
                         redesign_hint="")
    assert c.status == "hard_stop"

def test_calc_result_structure():
    step = Step(name="s", equation="x=1", variables={}, result=1.0, units="m", reference="test")
    constraint = ConstraintResult(name="c", status="pass", actual=1.0, limit=1.0, redesign_hint="")
    r = CalcResult(steps=[step], outputs={"x": {"value": 1.0, "units": "m"}}, constraints=[constraint])
    assert r.outputs["x"]["value"] == 1.0
    assert r.constraints[0].status == "pass"
