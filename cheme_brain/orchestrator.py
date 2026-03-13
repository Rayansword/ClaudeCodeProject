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
