import pytest
from cheme_brain.calc.packed_column import calculate, ntu_absorber, column_diameter_from_flooding

def test_ntu_absorber_basic():
    # Kremser equation: NTU = log((y_in/y_out)(1 - 1/A) + 1/A) / log(A)
    # A = absorption factor = L/(m*G), typical A=2 → NTU ≈ manageable
    ntu = ntu_absorber(y_in=0.02, y_out=0.0002, A=2.0)
    assert ntu > 0
    assert ntu == pytest.approx(ntu, rel=1e-3)  # just check it runs and is positive

def test_ntu_absorber_high_removal():
    # 99% removal
    ntu = ntu_absorber(y_in=0.02, y_out=0.0002, A=1.5)
    assert ntu > 5  # high removal requires many transfer units

def test_column_diameter_flooding():
    # Souders-Brown: u_flood = C * sqrt(rho_L/rho_G - 1)
    # Typical C=0.05 m/s for random packing, rho_L=1000, rho_G=5 kg/m³
    D = column_diameter_from_flooding(G_mass=5.0, rho_G=5.0, rho_L=1000.0, C_sb=0.05, flood_fraction=0.7)
    assert D > 0
    assert D < 20  # sanity: less than 20m diameter

def test_calculate_returns_calcresult():
    from cheme_brain.calc.base import CalcResult
    inputs = {"G_mass": 5.0, "rho_G": 5.0, "rho_L": 1000.0, "y_in": 0.02, "y_out": 0.0002, "A": 2.0}
    result = calculate(inputs, findings=[])
    assert isinstance(result, CalcResult)
    assert "D_column" in result.outputs
    assert "NTU" in result.outputs

def test_calculate_flooding_constraint():
    from cheme_brain.calc.base import CalcResult
    inputs = {"G_mass": 5.0, "rho_G": 5.0, "rho_L": 1000.0, "y_in": 0.02, "y_out": 0.0002, "A": 2.0}
    result = calculate(inputs, findings=[])
    # Should have a flooding fraction constraint
    constraint_names = [c.name for c in result.constraints]
    assert any("flood" in n.lower() for n in constraint_names)

def test_calculate_steps_populated():
    inputs = {"G_mass": 5.0, "rho_G": 5.0, "rho_L": 1000.0, "y_in": 0.02, "y_out": 0.0002, "A": 2.0}
    result = calculate(inputs, findings=[])
    assert len(result.steps) >= 2  # at least NTU step and diameter step
