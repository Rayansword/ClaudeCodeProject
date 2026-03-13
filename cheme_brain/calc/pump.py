"""Centrifugal pump calculations — head, power, NPSH check."""
import math
from typing import List, Dict, Any
from cheme_brain.calc.base import CalcResult, Step, ConstraintResult
from cheme_brain.agents.base import Finding

G = 9.81  # m/s2
NPSH_REQUIRED_DEFAULT = 3.0  # m, typical centrifugal pump


def pump_head(delta_P: float, rho: float, delta_z: float = 0.0) -> float:
    """
    Total pump head H = delta_P / (rho * g) + delta_z

    Args:
        delta_P: pressure rise, Pa
        rho: fluid density, kg/m3
        delta_z: elevation change, m (outlet minus inlet)
    Returns:
        H: total head, m
    """
    if rho <= 0:
        raise ValueError(f"rho must be > 0, got {rho}")
    return delta_P / (rho * G) + delta_z


def hydraulic_power(Q: float, rho: float, H: float) -> float:
    """
    Hydraulic power W_hyd = rho * g * Q * H

    Args:
        Q: volumetric flow rate, m3/s
        rho: fluid density, kg/m3
        H: total head, m
    Returns:
        W_hyd: hydraulic power, W
    """
    return rho * G * Q * H


def calculate(inputs: Dict[str, Any], findings: List[Finding]) -> CalcResult:
    """
    Pump calculation: head, hydraulic power, shaft power, NPSH check.

    Required: Q (m3/s), delta_P (Pa), rho (kg/m3)
    Optional: delta_z (m), eta (efficiency 0-1), NPSH_available (m), NPSH_required (m)
    """
    result = CalcResult()

    Q = float(inputs["Q"])
    delta_P = float(inputs["delta_P"])
    rho = float(inputs["rho"])
    delta_z = float(inputs.get("delta_z", 0.0))
    eta = float(inputs.get("eta", 0.75))
    if eta <= 0 or eta > 1:
        raise ValueError(f"eta must be in (0, 1], got {eta}")
    NPSH_avail = float(inputs.get("NPSH_available", 0.0))
    NPSH_req = float(inputs.get("NPSH_required", NPSH_REQUIRED_DEFAULT))

    # Override NPSH_required from findings
    for f in findings:
        if "npsh_required" in f.item.lower() or "npsh_r" in f.item.lower():
            try:
                NPSH_req = float(f.value)
            except (ValueError, TypeError):
                pass

    # Step 1: Pump head
    H = pump_head(delta_P, rho, delta_z)
    result.steps.append(Step(
        name="pump_head",
        equation="H = delta_P/(rho*g) + delta_z",
        variables={"delta_P": {"value": delta_P, "units": "Pa"},
                   "rho": {"value": rho, "units": "kg/m3"},
                   "delta_z": {"value": delta_z, "units": "m"}},
        result=H,
        units="m",
        reference="Darby & Chhabra Fluid Mechanics for Chemical Engineers, Ch. 7",
    ))
    result.outputs["pump_head"] = {"value": H, "units": "m"}

    # Step 2: Shaft power
    W_hyd = hydraulic_power(Q, rho, H)
    W_shaft = W_hyd / eta
    result.steps.append(Step(
        name="shaft_power",
        equation="W_shaft = rho*g*Q*H / eta",
        variables={"Q": {"value": Q, "units": "m3/s"}, "H": {"value": H, "units": "m"},
                   "eta": {"value": eta, "units": "-"}},
        result=W_shaft,
        units="W",
        reference="Darby & Chhabra Fluid Mechanics for Chemical Engineers, Ch. 7",
    ))
    result.outputs["shaft_power"] = {"value": W_shaft, "units": "W"}

    # NPSH constraint
    if NPSH_avail > 0:
        npsh_ok = NPSH_avail >= NPSH_req
        status = "PASS" if npsh_ok else "HARD_STOP"
        result.constraints.append(ConstraintResult(
            name="npsh_check",
            status=status,
            actual=NPSH_avail,
            limit=NPSH_req,
            redesign_hint="Increase suction head or reduce flow to prevent cavitation" if not npsh_ok else "",
        ))
    else:
        # No NPSH data — flag as a gap
        result.constraints.append(ConstraintResult(
            name="npsh_check",
            status="UNKNOWN",
            actual=0.0,
            limit=NPSH_req,
            redesign_hint="NPSH_available not provided — verify no cavitation risk",
        ))

    return result
