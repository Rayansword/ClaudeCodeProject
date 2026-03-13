import pytest
from cheme_brain.calc.vessel import calculate, vessel_volume, ld_ratio_check

def test_vessel_volume():
    # V = Q * tau
    V = vessel_volume(Q=0.01, tau=300.0)  # 0.01 m3/s, 5 min residence
    assert V == pytest.approx(3.0, rel=1e-6)

def test_ld_ratio_check_pass():
    status = ld_ratio_check(L=4.0, D=2.0)  # L/D = 2.0 — typical
    assert status == "PASS"

def test_ld_ratio_check_fail():
    status = ld_ratio_check(L=15.0, D=2.0)  # L/D = 7.5 — too high
    assert status == "FAIL"

def test_calculate_returns_calcresult():
    from cheme_brain.calc.base import CalcResult
    inputs = {"Q": 0.01, "tau": 300.0, "D": 2.0}
    result = calculate(inputs, findings=[])
    assert isinstance(result, CalcResult)
    assert "vessel_volume" in result.outputs
    assert "vessel_length" in result.outputs

def test_calculate_ld_constraint():
    inputs = {"Q": 0.01, "tau": 300.0, "D": 2.0}
    result = calculate(inputs, findings=[])
    constraint_names = [c.name for c in result.constraints]
    assert any("ld" in n.lower() or "l_d" in n.lower() for n in constraint_names)

def test_calculate_steps_populated():
    inputs = {"Q": 0.01, "tau": 300.0, "D": 2.0}
    result = calculate(inputs, findings=[])
    assert len(result.steps) >= 2
