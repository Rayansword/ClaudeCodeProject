"""Packed column (absorber/stripper) calculations — Kremser NTU + Souders-Brown flooding."""
import math
from typing import List, Dict, Any
from cheme_brain.calc.base import CalcResult, Step, ConstraintResult
from cheme_brain.agents.base import Finding


C_SB_DEFAULT = 0.05      # Souders-Brown constant, m/s (random packing, typical)
FLOOD_FRACTION_DEFAULT = 0.70  # design at 70% of flood


def ntu_absorber(y_in: float, y_out: float, A: float) -> float:
    """
    Kremser equation for number of transfer units (NTU) for absorption.

    Args:
        y_in: inlet gas mole fraction of solute
        y_out: outlet gas mole fraction of solute
        A: absorption factor = L/(m*G), where m = equilibrium constant

    Returns:
        NTU (dimensionless)

    Reference: Kremser (1930); Seader & Henley "Separation Process Principles"
    """
    if A == 1.0:
        # L'Hopital limiting case
        return (y_in - y_out) / y_out
    return math.log((y_in / y_out) * (1 - 1 / A) + 1 / A) / math.log(A)


def column_diameter_from_flooding(
    G_mass: float,
    rho_G: float,
    rho_L: float,
    C_sb: float = C_SB_DEFAULT,
    flood_fraction: float = FLOOD_FRACTION_DEFAULT,
) -> float:
    """
    Souders-Brown approach to column diameter sizing.

    u_flood = C_sb * sqrt((rho_L - rho_G) / rho_G)
    u_design = flood_fraction * u_flood
    A_column = G_mass / (rho_G * u_design)
    D = sqrt(4 * A / pi)

    Args:
        G_mass: gas mass flow rate, kg/s
        rho_G: gas density, kg/m3
        rho_L: liquid density, kg/m3
        C_sb: Souders-Brown constant, m/s
        flood_fraction: fraction of flooding velocity for design

    Returns:
        D_column: column diameter, m
    """
    u_flood = C_sb * math.sqrt((rho_L - rho_G) / rho_G)
    u_design = flood_fraction * u_flood
    A_column = G_mass / (rho_G * u_design)
    return math.sqrt(4 * A_column / math.pi)


def calculate(inputs: Dict[str, Any], findings: List[Finding]) -> CalcResult:
    """
    Packed column calculation: NTU (Kremser) + column diameter (Souders-Brown).

    Required inputs keys: G_mass, rho_G, rho_L, y_in, y_out, A
    Optional: C_sb, flood_fraction

    findings: list of Finding from research agents (may override defaults)
    """
    result = CalcResult()

    # --- Override defaults from findings ---
    C_sb = float(inputs.get("C_sb", C_SB_DEFAULT))
    flood_fraction = float(inputs.get("flood_fraction", FLOOD_FRACTION_DEFAULT))
    for f in findings:
        if "souders" in f.item.lower() or "C_sb" in f.item:
            try:
                C_sb = float(f.value)
            except (ValueError, TypeError):
                pass

    G_mass = float(inputs["G_mass"])
    rho_G = float(inputs["rho_G"])
    rho_L = float(inputs["rho_L"])
    y_in = float(inputs["y_in"])
    y_out = float(inputs["y_out"])
    A = float(inputs["A"])

    # --- Step 1: NTU via Kremser ---
    ntu_val = ntu_absorber(y_in, y_out, A)
    result.steps.append(Step(
        name="NTU_Kremser",
        equation="NTU = log((y_in/y_out)(1-1/A) + 1/A) / log(A)",
        variables={"y_in": {"value": y_in, "units": "-"}, "y_out": {"value": y_out, "units": "-"},
                   "A": {"value": A, "units": "-"}},
        result=ntu_val,
        units="-",
        reference="Kremser (1930); Seader & Henley Separation Process Principles",
    ))
    result.outputs["NTU"] = {"value": ntu_val, "units": "-"}

    # --- Step 2: Column diameter (Souders-Brown) ---
    D = column_diameter_from_flooding(G_mass, rho_G, rho_L, C_sb, flood_fraction)
    u_flood = C_sb * math.sqrt((rho_L - rho_G) / rho_G)
    u_design = flood_fraction * u_flood
    result.steps.append(Step(
        name="Column_diameter_Souders_Brown",
        equation="D = sqrt(4*G_mass/(pi*rho_G*flood_fraction*C_sb*sqrt((rho_L-rho_G)/rho_G)))",
        variables={"G_mass": {"value": G_mass, "units": "kg/s"}, "rho_G": {"value": rho_G, "units": "kg/m3"},
                   "rho_L": {"value": rho_L, "units": "kg/m3"}, "C_sb": {"value": C_sb, "units": "m/s"},
                   "flood_fraction": {"value": flood_fraction, "units": "-"}},
        result=D,
        units="m",
        reference="Souders & Brown (1934); BRE Rules of Thumb for ChE",
    ))
    result.outputs["D_column"] = {"value": D, "units": "m"}

    # --- Flooding constraint ---
    A_col = math.pi * D ** 2 / 4
    u_actual = G_mass / (rho_G * A_col)
    actual_flood_frac = u_actual / u_flood if u_flood > 0 else 0.0
    status = "PASS" if actual_flood_frac <= 0.85 else "FAIL"
    result.constraints.append(ConstraintResult(
        name="flooding_fraction",
        status=status,
        actual=actual_flood_frac,
        limit=0.85,
        redesign_hint="Increase column diameter or reduce gas flow" if status == "FAIL" else "",
    ))

    return result
