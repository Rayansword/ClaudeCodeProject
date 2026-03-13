import pytest
from cheme_brain.calc.pump import calculate, pump_head, hydraulic_power

def test_pump_head_basic():
    # h = (P2 - P1) / (rho * g) + delta_z
    # P2-P1=500 kPa, rho=1000 kg/m3, g=9.81, delta_z=10 m
    h = pump_head(delta_P=500e3, rho=1000.0, delta_z=10.0)
    assert h == pytest.approx(500e3 / (1000 * 9.81) + 10.0, rel=1e-4)

def test_hydraulic_power():
    # W = rho * g * Q * H
    # Q=0.01 m3/s, H=60m, rho=1000 → W = 1000*9.81*0.01*60 = 5886 W
    W = hydraulic_power(Q=0.01, rho=1000.0, H=60.0)
    assert W == pytest.approx(5886.0, rel=1e-3)

def test_calculate_returns_calcresult():
    from cheme_brain.calc.base import CalcResult
    inputs = {"Q": 0.01, "delta_P": 500e3, "rho": 1000.0, "delta_z": 10.0, "eta": 0.75, "NPSH_available": 5.0}
    result = calculate(inputs, findings=[])
    assert isinstance(result, CalcResult)
    assert "pump_head" in result.outputs
    assert "shaft_power" in result.outputs

def test_calculate_npsh_constraint():
    inputs = {"Q": 0.01, "delta_P": 500e3, "rho": 1000.0, "delta_z": 10.0, "eta": 0.75, "NPSH_available": 5.0}
    result = calculate(inputs, findings=[])
    constraint_names = [c.name for c in result.constraints]
    assert any("npsh" in n.lower() for n in constraint_names)

def test_calculate_steps_populated():
    inputs = {"Q": 0.01, "delta_P": 500e3, "rho": 1000.0, "delta_z": 10.0, "eta": 0.75, "NPSH_available": 5.0}
    result = calculate(inputs, findings=[])
    assert len(result.steps) >= 2
