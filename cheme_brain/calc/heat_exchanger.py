"""
Shell-and-tube heat exchanger sizing — Kern method.
Reference: Kern (1950) Process Heat Transfer, Chapters 3, 7, 12.
"""
import math
from cheme_brain.calc.base import CalcResult, Step, ConstraintResult

U_ASSUMED_DEFAULT = 850.0   # W/m2K, Kern Table 8, liquid-liquid amine service (conservative)
Ft_DEFAULT = 0.9            # LMTD correction factor, 1-2 exchanger, Kern Fig 18
RF_AMINE = 0.000176         # fouling factor m2K/W, TEMA amine service


def lmtd(T_hot_in: float, T_hot_out: float, T_cold_in: float, T_cold_out: float) -> float:
    """Log Mean Temperature Difference (countercurrent). Kern (1950) Eq. 3.4"""
    dT1 = T_hot_in - T_cold_out
    dT2 = T_hot_out - T_cold_in
    if abs(dT1 - dT2) < 1e-6:
        return dT1
    return (dT1 - dT2) / math.log(dT1 / dT2)


def overall_u_required(Q: float, A: float, lmtd_val: float, Ft: float) -> float:
    """U_required = Q / (A * Ft * LMTD). Kern Eq. 6.1"""
    return Q / (A * Ft * lmtd_val)


def area_required(Q: float, U: float, lmtd_val: float, Ft: float) -> float:
    """A = Q / (U * Ft * LMTD). Kern Eq. 6.1 rearranged"""
    return Q / (U * Ft * lmtd_val)


def _get_U_assumed(findings: list) -> float:
    for f in findings:
        if f.item in ("U_overall", "U_assumed") and f.type == "value":
            try:
                return float(f.value)
            except ValueError:
                pass
    return U_ASSUMED_DEFAULT


def calculate(inputs: dict, findings: list) -> CalcResult:
    steps = []
    outputs = {}
    constraints = []

    Q = inputs["Q_duty"]
    T_hi = inputs["T_hot_in"]
    T_ho = inputs["T_hot_out"]
    T_ci = inputs["T_cold_in"]
    T_co = inputs["T_cold_out"]

    # Step 1: LMTD
    LMTD_val = lmtd(T_hi, T_ho, T_ci, T_co)
    steps.append(Step(
        name="Log Mean Temperature Difference (countercurrent)",
        equation="LMTD = (ΔT₁ - ΔT₂) / ln(ΔT₁/ΔT₂)",
        variables={
            "ΔT₁": {"value": T_hi - T_co, "units": "°C", "description": "Hot inlet − Cold outlet"},
            "ΔT₂": {"value": T_ho - T_ci, "units": "°C", "description": "Hot outlet − Cold inlet"},
            "LMTD": {"value": round(LMTD_val, 2), "units": "°C", "description": "Log mean temperature difference"},
        },
        result=round(LMTD_val, 2), units="°C",
        reference="Kern (1950) Process Heat Transfer, Ch. 3, Eq. 3.4"
    ))
    outputs["LMTD"] = {"value": round(LMTD_val, 2), "units": "°C"}

    # Step 2: LMTD correction factor
    Ft = Ft_DEFAULT
    LMTD_eff = Ft * LMTD_val
    steps.append(Step(
        name="LMTD Correction Factor (1-2 exchanger)",
        equation="LMTD_corrected = Ft × LMTD",
        variables={
            "Ft":   {"value": Ft, "units": "dimensionless", "description": "Correction factor, 1-2 STHE"},
            "LMTD": {"value": round(LMTD_val, 2), "units": "°C", "description": "Countercurrent LMTD"},
            "LMTD_corrected": {"value": round(LMTD_eff, 2), "units": "°C", "description": "Effective LMTD"},
        },
        result=round(LMTD_eff, 2), units="°C",
        reference="Kern (1950) Fig. 18; Ft ≈ 0.9 for typical 1-2 amine service"
    ))
    outputs["LMTD_eff"] = {"value": round(LMTD_eff, 2), "units": "°C"}

    # Step 3: Required heat transfer area
    U_assumed = _get_U_assumed(findings)
    A_req = area_required(Q, U_assumed, LMTD_val, Ft)
    steps.append(Step(
        name="Required Heat Transfer Area",
        equation="A = Q / (U × Ft × LMTD)",
        variables={
            "Q":    {"value": Q, "units": "W", "description": "Duty"},
            "U":    {"value": U_assumed, "units": "W/m²K", "description": "Assumed U (Kern Table 8, amine liquid service)"},
            "Ft":   {"value": Ft, "units": "dimensionless", "description": "LMTD correction"},
            "LMTD": {"value": round(LMTD_val, 2), "units": "°C", "description": "Log mean ΔT"},
            "A":    {"value": round(A_req, 2), "units": "m²", "description": "Required area"},
        },
        result=round(A_req, 2), units="m²",
        reference="Kern (1950) Process Heat Transfer, Ch. 6, Eq. 6.1"
    ))
    outputs["A_required"] = {"value": round(A_req, 2), "units": "m²"}

    # Constraint: LMTD must be positive
    if LMTD_val <= 0:
        constraints.append(ConstraintResult(
            name="LMTD feasibility", status="hard_stop",
            actual=LMTD_val, limit=0.0, redesign_hint=""
        ))
    else:
        constraints.append(ConstraintResult(
            name="LMTD feasibility", status="pass",
            actual=round(LMTD_val, 2), limit=0.0, redesign_hint=""
        ))

    # Constraint: area sanity
    constraints.append(ConstraintResult(
        name="Heat transfer area (single shell limit)",
        status="pass" if 1.0 <= A_req <= 2000.0 else "fail",
        actual=round(A_req, 2), limit=2000.0,
        redesign_hint="Split into multiple shells if A > 2000 m²"
    ))

    return CalcResult(steps=steps, outputs=outputs, constraints=constraints)
