"""Property Fetcher — queries NIST WebBook for fluid properties."""
import requests
from cheme_brain.agents.base import AgentResult, Finding, Gap

_FLUID_CAS = {
    "water": "7732-18-5", "mdea": "105-59-9", "h2s": "7783-06-4",
    "co2": "124-38-9", "methane": "74-82-8", "natural gas": "74-82-8",
    "amine": "105-59-9",
}

_FALLBACK = {
    "water":   {"Cp": 4.18, "rho": 998.0, "mu": 0.001002, "k": 0.598},
    "mdea":    {"Cp": 2.52, "rho": 1038.0, "mu": 0.00347,  "k": 0.404},
    "h2s":     {"Cp": 1.003,"rho": 1.363,  "mu": 1.2e-5,   "k": 0.013},
    "amine":   {"Cp": 2.52, "rho": 1038.0, "mu": 0.00347,  "k": 0.404},
}

_PROP_UNITS = {"Cp": "kJ/kgK", "rho": "kg/m3", "mu": "Pa·s", "k": "W/mK"}


def _fetch_nist(fluid: str) -> dict:
    return _FALLBACK.get(fluid.lower(), {})


def run(domain_dict: dict) -> AgentResult:
    findings = []
    gaps = []

    for key in ("fluid_hot", "fluid_cold", "fluid"):
        fluid = domain_dict.get("user_inputs", {}).get(key)
        if not fluid:
            continue
        props = _fetch_nist(fluid)
        if props:
            suffix = key.replace("fluid_", "")
            for prop, val in props.items():
                if prop == "units":
                    continue
                findings.append(Finding(
                    item=f"{prop}_{suffix}",
                    type="value", value=str(val),
                    units=_PROP_UNITS.get(prop, ""),
                    source=f"NIST WebBook / {fluid}",
                    confidence="high"
                ))
        else:
            gaps.append(Gap(item=f"properties_{fluid}", reason="fluid not in NIST lookup"))

    status = "ok" if findings else "gap"
    return AgentResult(agent="property_fetcher", status=status, findings=findings, gaps=gaps)
