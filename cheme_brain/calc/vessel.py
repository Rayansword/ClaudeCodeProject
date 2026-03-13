"""Pressure vessel sizing — residence time, L/D check."""
import math
from typing import List, Dict, Any
from cheme_brain.calc.base import CalcResult, Step, ConstraintResult
from cheme_brain.agents.base import Finding

LD_MIN = 1.5
LD_MAX = 5.0  # typical range per GPSA / BRE Rules of Thumb


def vessel_volume(Q: float, tau: float) -> float:
    """
    Required vessel volume V = Q * tau

    Args:
        Q: volumetric flow rate, m3/s
        tau: residence time, s
    Returns:
        V: vessel volume, m3
    """
    if Q <= 0:
        raise ValueError(f"Q must be > 0, got {Q}")
    if tau <= 0:
        raise ValueError(f"tau must be > 0, got {tau}")
    return Q * tau


def ld_ratio_check(L: float, D: float) -> str:
    """
    Check L/D ratio against typical vessel design range (1.5–5.0).
    Returns 'PASS' or 'FAIL'.
    """
    if D <= 0:
        raise ValueError(f"D must be > 0, got {D}")
    ld = L / D
    return "PASS" if LD_MIN <= ld <= LD_MAX else "FAIL"


def calculate(inputs: Dict[str, Any], findings: List[Finding]) -> CalcResult:
    """
    Vessel sizing: volume from residence time, then length from diameter.

    Required: Q (m3/s), tau (s), D (m)
    Optional: fill_fraction (default 0.8 — vessel 80% full)
    """
    result = CalcResult()

    Q = float(inputs["Q"])
    tau = float(inputs["tau"])
    D = float(inputs["D"])
    fill = float(inputs.get("fill_fraction", 0.8))
    if not (0 < fill <= 1):
        raise ValueError(f"fill_fraction must be in (0, 1], got {fill}")

    # Step 1: Required liquid volume
    V_liquid = vessel_volume(Q, tau)
    V_vessel = V_liquid / fill  # total vessel volume accounting for ullage
    result.steps.append(Step(
        name="vessel_volume",
        equation="V = Q * tau / fill_fraction",
        variables={"Q": {"value": Q, "units": "m3/s"}, "tau": {"value": tau, "units": "s"},
                   "fill_fraction": {"value": fill, "units": "-"}},
        result=V_vessel,
        units="m3",
        reference="GPSA Engineering Data Book; BRE Rules of Thumb for ChE",
    ))
    result.outputs["vessel_volume"] = {"value": V_vessel, "units": "m3"}

    # Step 2: Vessel length from volume and diameter
    A_cross = math.pi * D ** 2 / 4
    L = V_vessel / A_cross
    result.steps.append(Step(
        name="vessel_length",
        equation="L = V / (pi * D^2 / 4)",
        variables={"V": {"value": V_vessel, "units": "m3"}, "D": {"value": D, "units": "m"}},
        result=L,
        units="m",
        reference="GPSA Engineering Data Book",
    ))
    result.outputs["vessel_length"] = {"value": L, "units": "m"}

    # L/D constraint
    ld_status = ld_ratio_check(L, D)
    ld = L / D
    result.constraints.append(ConstraintResult(
        name="ld_ratio",
        status=ld_status,
        actual=ld,
        limit=LD_MAX,
        redesign_hint=f"L/D={ld:.1f} outside [{LD_MIN},{LD_MAX}] — adjust D or tau" if ld_status == "FAIL" else "",
    ))

    return result
