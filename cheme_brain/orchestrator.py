import re
from typing import Optional

# Required inputs per equipment type
_REQUIRED_INPUTS = {
    "heat_exchanger": ["Q_duty", "T_hot_in", "T_hot_out", "T_cold_in", "T_cold_out",
                       "m_hot", "m_cold", "fluid_hot", "fluid_cold", "P_operating"],
    "packed_column":  ["gas_flow_rate", "liquid_flow_rate", "T_inlet", "P_operating",
                       "acid_gas_in", "acid_gas_out", "solvent_concentration"],
    "pump":           ["flow_rate", "head_required", "fluid", "T_operating", "P_suction", "P_discharge"],
    "vessel":         ["fluid_phase", "flow_rate", "T_operating", "P_operating", "residence_time_min"],
    "separator":      ["fluid_phase", "flow_rate", "T_operating", "P_operating", "residence_time_min"],
}

# Domain + equipment keyword rules: (pattern, domain, equipment)
_RULES = [
    (r"heat.exchanger|shell.and.tube|shell.tube|lean.rich.exchanger|amine.cooler|reboiler", "heat_exchanger", "shell_and_tube"),
    (r"absorber|absorption.column|contactor|sweetening.column", "packed_column", "absorber"),
    (r"regenerator|stripper|stripping.column|reboiler.column", "packed_column", "stripper"),
    (r"pump|circulation.pump|amine.pump|booster.pump", "pump", "centrifugal"),
    (r"knockout.drum|knock.out|slug.catcher|scrubber.vessel|flash.drum|flash.vessel|suction.drum", "vessel", "knockout_drum"),
    (r"two.phase.sep|three.phase.sep|gas.liquid.sep|gas\/liquid.sep", "separator", "two_phase"),
    (r"separator", "separator", "two_phase"),  # generic separator → two_phase default
]

# Simple numeric extraction patterns
_TEMP_PATTERNS = [
    (r"hot\s+in(?:let)?\s+([\d.]+)\s*[Cc]", "T_hot_in"),
    (r"hot\s+out(?:let)?\s+([\d.]+)\s*[Cc]", "T_hot_out"),
    (r"cold\s+in(?:let)?\s+([\d.]+)\s*[Cc]", "T_cold_in"),
    (r"cold\s+out(?:let)?\s+([\d.]+)\s*[Cc]", "T_cold_out"),
]


def classify_request(request: str) -> Optional[dict]:
    """
    Phase 0: map natural language request to domain dict.
    Returns None if domain cannot be determined.
    """
    lower = request.lower()

    domain = None
    equipment = None
    for pattern, d, e in _RULES:
        if re.search(pattern, lower):
            domain = d
            equipment = e
            break

    if domain is None:
        return None

    user_inputs = {}
    for pattern, key in _TEMP_PATTERNS:
        m = re.search(pattern, lower)
        if m:
            user_inputs[key] = float(m.group(1))

    return {
        "domain": domain,
        "equipment": equipment,
        "required_inputs": _REQUIRED_INPUTS.get(domain, []),
        "user_inputs": user_inputs,
    }


from cheme_brain.agents.base import confidence_rank

# #btw callouts for common missing variables
_BTW_CALLOUTS = {
    "MDEA_loading":    "Kohl & Nielsen Gas Purification §12.4",
    "H2S_equilibrium": "Kohl & Nielsen Gas Purification §3.2",
    "packing_HTU":     "Treybal Mass Transfer Operations §6 #btw",
    "relief_area":     "API 520/521 #btw",
    "valve_Kv":        "Crane TP-410 #btw",
}


def run_gap_check(domain_dict: dict, findings: list, equation_unknowns: dict = None) -> dict:
    """
    Phase 2: DOF analysis.

    DOF = len(required_inputs) - len(user_inputs) - len(value-resolved) - equation_dof_reduction

    Value findings (type='value', confidence >= medium) each reduce DOF by 1.
    Equation findings (type='equation', confidence >= medium) reduce DOF by (unknowns_resolved - 1).

    Returns {"dof": int, "status": "pass"|"fail", "missing": list[str], "resolved": list[str]}
    """
    equation_unknowns = equation_unknowns or {}
    required = set(domain_dict.get("required_inputs", []))
    resolved = set(domain_dict.get("user_inputs", {}).keys())
    equation_dof_reduction = 0

    for f in findings:
        if confidence_rank(f.confidence) < confidence_rank("medium"):
            continue
        if f.type == "equation":
            n = equation_unknowns.get(f.item, 1)
            equation_dof_reduction += max(0, n - 1)
        elif f.item in required:
            resolved.add(f.item)

    missing = required - resolved
    dof = max(0, len(missing) - equation_dof_reduction)

    missing_with_btw = []
    for item in sorted(missing):
        btw = _BTW_CALLOUTS.get(item, "")
        missing_with_btw.append({"item": item, "btw": btw})

    return {
        "dof": dof,
        "status": "pass" if dof == 0 else "fail",
        "missing": [m["item"] for m in missing_with_btw],
        "missing_detail": missing_with_btw,
        "resolved": sorted(resolved),
    }


from cheme_brain.agents.source_researcher import run as run_source
from cheme_brain.agents.property_fetcher import run as run_properties
from cheme_brain.agents.standards_checker import run as run_standards
from cheme_brain.agents.example_hunter import run as run_examples
from cheme_brain.agents.base import deduplicate_findings
from cheme_brain.verify.checker import check
from cheme_brain.report.renderer import render


def _dispatch_calc(domain: str, inputs: dict, findings: list):
    """Phase 3: route to domain-specific calc module."""
    if domain == "heat_exchanger":
        from cheme_brain.calc.heat_exchanger import calculate
    elif domain == "packed_column":
        from cheme_brain.calc.packed_column import calculate
    elif domain == "pump":
        from cheme_brain.calc.pump import calculate
    elif domain in ("vessel", "separator"):
        from cheme_brain.calc.vessel import calculate
    else:
        from cheme_brain.calc.base import CalcResult
        return CalcResult()  # unknown domain — empty result
    return calculate(inputs, findings)


def orchestrate(request: str, extra_inputs: dict = None) -> str:
    """
    Full ChemE Brain pipeline:
      Phase 0: classify
      Phase 1: 4 research agents → merge findings
      Phase 2: DOF gap check
      Phase 3: calculate
      Phase 4: verify (Ouroboros inner loop)
      Phase 5: render report

    Returns markdown report string.
    extra_inputs: override / supplement extracted inputs for Phase 3 calc.
    """
    extra_inputs = extra_inputs or {}

    # Phase 0 — classify
    domain_dict = classify_request(request)
    if domain_dict is None:
        return (
            "# ChemE Brain\n\n**Equipment type not recognised.**\n\n"
            "Specify one of: heat exchanger, absorber, stripper, pump, vessel, separator."
        )

    domain = domain_dict["domain"]

    # Phase 1 — research (sequential, findings merged)
    all_findings = []
    all_gaps = []

    for run_fn in (run_source, run_properties, run_standards, run_examples):
        try:
            result = run_fn(domain_dict)
            all_findings.extend(result.findings)
            all_gaps.extend(result.gaps)
        except Exception:
            pass  # agent failure is non-fatal; gaps will surface

    deduped = deduplicate_findings(all_findings)

    # Phase 2 — gap check
    gap_result = run_gap_check(domain_dict, deduped)

    # Phase 3 — calculate
    # Merge: extracted user_inputs + extra_inputs (extra wins on conflict)
    calc_inputs = {**domain_dict.get("user_inputs", {}), **extra_inputs}

    # Key alias: heat_exchanger calc expects Q_duty; allow caller to pass Q
    if domain == "heat_exchanger" and "Q" in calc_inputs and "Q_duty" not in calc_inputs:
        calc_inputs["Q_duty"] = calc_inputs["Q"]

    try:
        calc_result = _dispatch_calc(domain, calc_inputs, deduped)
    except (KeyError, ValueError) as exc:
        # Missing required inputs — return gap report instead of crashing
        from cheme_brain.calc.base import CalcResult
        from cheme_brain.verify.checker import VerifyResult
        calc_result = CalcResult()
        verify_result = VerifyResult(
            verdict="FAIL",
            hard_stop=False,
            redesign_hints=[f"Missing inputs for calculation: {exc}"],
        )
        return render(request, calc_inputs, deduped, calc_result, verify_result, gaps=all_gaps)

    # Phase 4 — verify
    verify_result = check(calc_result)

    # Phase 5 — render
    return render(request, calc_inputs, deduped, calc_result, verify_result, gaps=all_gaps)
