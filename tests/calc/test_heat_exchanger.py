import math
from cheme_brain.calc.heat_exchanger import calculate, lmtd, overall_u_required, area_required

def test_lmtd_countercurrent():
    # Hot: 120→60°C, Cold: 35→85°C (countercurrent)
    result = lmtd(T_hot_in=120, T_hot_out=60, T_cold_in=35, T_cold_out=85)
    # dT1 = 120-85=35, dT2 = 60-35=25
    expected = (35 - 25) / math.log(35 / 25)
    assert abs(result - expected) < 0.01

def test_lmtd_equal_terminals_returns_value():
    # When dT1 == dT2, LMTD = dT (no log needed)
    result = lmtd(T_hot_in=100, T_hot_out=60, T_cold_in=40, T_cold_out=80)
    # dT1=20, dT2=20 → LMTD=20
    assert abs(result - 20.0) < 0.01

def test_overall_u_required():
    Q = 1_500_000  # W
    A = 50.0       # m2
    lmtd_val = 29.0
    Ft = 0.9
    U = overall_u_required(Q, A, lmtd_val, Ft)
    expected = Q / (A * Ft * lmtd_val)
    assert abs(U - expected) < 0.1

def test_area_required():
    Q = 1_500_000  # W
    U = 850        # W/m2K
    lmtd_val = 29.0
    Ft = 0.9
    A = area_required(Q, U, lmtd_val, Ft)
    expected = Q / (U * Ft * lmtd_val)
    assert abs(A - expected) < 0.01

def test_calculate_returns_calc_result():
    inputs = {
        "Q_duty": 1_500_000,
        "T_hot_in": 120, "T_hot_out": 60,
        "T_cold_in": 35, "T_cold_out": 85,
        "m_hot": 10.0, "m_cold": 8.0,
        "fluid_hot": "water", "fluid_cold": "water",
        "P_operating": 5e5,
    }
    findings = []
    result = calculate(inputs, findings)
    assert len(result.steps) >= 3  # at least LMTD, U_required, Area
    assert "A_required" in result.outputs
    assert result.outputs["A_required"]["value"] > 0

def test_calculate_adds_constraint_results():
    inputs = {
        "Q_duty": 1_500_000,
        "T_hot_in": 120, "T_hot_out": 60,
        "T_cold_in": 35, "T_cold_out": 85,
        "m_hot": 10.0, "m_cold": 8.0,
        "fluid_hot": "water", "fluid_cold": "water",
        "P_operating": 5e5,
    }
    result = calculate(inputs, [])
    constraint_names = [c.name for c in result.constraints]
    assert any("LMTD" in n or "area" in n.lower() for n in constraint_names)
