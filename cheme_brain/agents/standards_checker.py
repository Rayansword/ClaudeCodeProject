"""Standards Checker — returns embedded TEMA/API/ASME constraint values."""
from cheme_brain.agents.base import AgentResult, Finding

_STANDARDS = {
    "heat_exchanger": [
        Finding("TEMA_type", "standard", "E-shell (single-pass shell, most common)", "", "TEMA 10th Ed. §1.1", "high"),
        Finding("baffle_spacing_min", "value", "0.2", "× shell_ID", "TEMA §6.1.2 / Kern Ch.12", "high"),
        Finding("baffle_spacing_max", "value", "1.0", "× shell_ID", "TEMA §6.1.2 / Kern Ch.12", "high"),
        Finding("L_D_ratio_min", "value", "5", "dimensionless", "Kern rules of thumb Ch.1", "high"),
        Finding("L_D_ratio_max", "value", "10", "dimensionless", "Kern rules of thumb Ch.1", "high"),
        Finding("Re_turbulent_min", "value", "10000", "dimensionless", "Kern Ch.7 / Incropera §8.1", "high"),
        Finding("fouling_factor_amine", "value", "0.000176", "m2K/W", "TEMA RGP-T-2.4 amine service", "high"),
        Finding("SAES_note", "standard",
                "Verify against SAES-E-001 (Heat Exchanger Design) and SAES-E-004 (TEMA compliance) before final design",
                "", "Saudi Aramco SAES — obtain from supervisor", "medium"),
    ],
    "packed_column": [
        Finding("flooding_fraction_max", "value", "0.70", "dimensionless", "Branan Rules of Thumb §3 / Sinnott §11.3", "high"),
        Finding("L_G_ratio_typical", "value", "5-15", "L/kg gas", "CSM Gas Treating Notes / Kohl&Nielsen §5 #btw", "medium"),
        Finding("SAES_note", "standard",
                "Verify against SAES-E-005 (Absorption/Stripping Columns) before final design",
                "", "Saudi Aramco SAES — obtain from supervisor", "medium"),
    ],
    "pump": [
        Finding("NPSH_margin_min", "value", "0.6", "m", "API 610 §6.1.14", "high"),
        Finding("SAES_note", "standard",
                "Verify against SAES-J-902 (Centrifugal Pumps) before final design",
                "", "Saudi Aramco SAES — obtain from supervisor", "medium"),
    ],
    "vessel": [
        Finding("residence_time_liquid_min", "value", "5", "min", "Branan Rules of Thumb §5", "high"),
        Finding("L_D_ratio_max", "value", "5", "dimensionless", "Sinnott & Towler §13.2", "high"),
        Finding("API_12J_separator_std", "standard", "API 12J: Specification for Oil and Gas Separators", "", "API 12J (separators)", "high"),
        Finding("SAES_note", "standard",
                "Verify against SAES-D-001 (Pressure Vessel Design) before final design",
                "", "Saudi Aramco SAES — obtain from supervisor", "medium"),
    ],
    "separator": [
        Finding("residence_time_liquid_min", "value", "5", "min", "Branan Rules of Thumb §5", "high"),
        Finding("L_D_ratio_max", "value", "5", "dimensionless", "Sinnott & Towler §13.2", "high"),
        Finding("API_12J_separator_std", "standard", "API 12J: Specification for Oil and Gas Separators", "", "API 12J (separators)", "high"),
        Finding("SAES_note", "standard",
                "Verify against SAES-D-001 before final design",
                "", "Saudi Aramco SAES — obtain from supervisor", "medium"),
    ],
}


def run(domain_dict: dict) -> AgentResult:
    domain = domain_dict.get("domain", "")
    findings = _STANDARDS.get(domain, [])
    status = "ok" if findings else "gap"
    return AgentResult(agent="standards_checker", status=status, findings=findings, gaps=[])
