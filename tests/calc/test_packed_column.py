import pytest
from cheme_brain.calc.packed_column import calculate, ntu_absorber, column_diameter_from_flooding


def test_ntu_absorber_basic():
    # Kremser: NTU = log((y_in/y_out)(1-1/A) + 1/A) / log(A)
    # y_in=0.02, y_out=0.0002, A=2.0 → log((100)(0.5)+0.5)/log(2) = log(50.5)/log(2) ≈ 5.659
    ntu = ntu_absorber(y_in=0.02, y_out=0.0002, A=2.0)
    assert ntu == pytest.approx(5.659, rel=0.01)


def test_ntu_absorber_high_removal():
    # y_in=0.02, y_out=0.0002, A=1.5
    # NTU = log((100)(1-1/1.5) + 1/1.5) / log(1.5) = log(67.0/log(1.5) ≈ 8.697
    ntu = ntu_absorber(y_in=0.02, y_out=0.0002, A=1.5)
    assert ntu == pytest.approx(8.697, rel=0.01)


def test_ntu_absorber_A_equals_one():
    # A=1 special case: NTU = (y_in - y_out) / y_out
    ntu = ntu_absorber(y_in=0.02, y_out=0.0002, A=1.0)
    expected = (0.02 - 0.0002) / 0.0002  # = 99.0
    assert ntu == pytest.approx(expected, rel=1e-6)


def test_column_diameter_flooding():
    # Souders-Brown: u_flood = C * sqrt(rho_L/rho_G - 1)
    # Typical C=0.05 m/s for random packing, rho_L=1000, rho_G=5 kg/m³
    D = column_diameter_from_flooding(G_mass=5.0, rho_G=5.0, rho_L=1000.0, C_sb=0.05, flood_fraction=0.7)
    assert D > 0
    assert D < 20  # sanity: less than 20 m diameter


def test_column_diameter_invalid_inputs():
    with pytest.raises(ValueError):
        column_diameter_from_flooding(G_mass=5.0, rho_G=5.0, rho_L=1000.0, flood_fraction=0.0)
    with pytest.raises(ValueError):
        column_diameter_from_flooding(G_mass=5.0, rho_G=0.0, rho_L=1000.0)
    with pytest.raises(ValueError):
        column_diameter_from_flooding(G_mass=5.0, rho_G=1000.0, rho_L=5.0)  # rho_L < rho_G


def test_calculate_returns_calcresult():
    from cheme_brain.calc.base import CalcResult
    inputs = {"G_mass": 5.0, "rho_G": 5.0, "rho_L": 1000.0, "y_in": 0.02, "y_out": 0.0002, "A": 2.0}
    result = calculate(inputs, findings=[])
    assert isinstance(result, CalcResult)
    assert "D_column" in result.outputs
    assert "NTU" in result.outputs


def test_calculate_flooding_constraint():
    inputs = {"G_mass": 5.0, "rho_G": 5.0, "rho_L": 1000.0, "y_in": 0.02, "y_out": 0.0002, "A": 2.0}
    result = calculate(inputs, findings=[])
    constraint_names = [c.name for c in result.constraints]
    assert any("flood" in n.lower() for n in constraint_names)
    # Default flood_fraction=0.70 ≤ 0.85 → PASS
    flood_c = next(c for c in result.constraints if "flood" in c.name)
    assert flood_c.status == "PASS"


def test_calculate_steps_populated():
    inputs = {"G_mass": 5.0, "rho_G": 5.0, "rho_L": 1000.0, "y_in": 0.02, "y_out": 0.0002, "A": 2.0}
    result = calculate(inputs, findings=[])
    assert len(result.steps) >= 2  # NTU step + diameter step
