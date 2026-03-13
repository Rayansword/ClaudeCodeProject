from cheme_brain.orchestrator import classify_request

def test_heat_exchanger_keywords():
    result = classify_request("design a shell and tube heat exchanger for lean amine cooling")
    assert result["domain"] == "heat_exchanger"
    assert result["equipment"] == "shell_and_tube"

def test_absorber_keywords():
    result = classify_request("size the MDEA absorber column for 100 MMSCFD")
    assert result["domain"] == "packed_column"
    assert result["equipment"] == "absorber"

def test_stripper_keywords():
    result = classify_request("design the amine regenerator stripper")
    assert result["domain"] == "packed_column"
    assert result["equipment"] == "stripper"

def test_pump_keywords():
    result = classify_request("size the amine circulation pump")
    assert result["domain"] == "pump"
    assert result["equipment"] == "centrifugal"

def test_vessel_keywords():
    result = classify_request("design a knockout drum for the inlet separator")
    assert result["domain"] == "vessel"
    assert result["equipment"] == "knockout_drum"

def test_separator_keywords():
    result = classify_request("size a two-phase gas liquid separator")
    assert result["domain"] == "separator"
    assert result["equipment"] == "two_phase"

def test_unknown_domain_returns_none():
    result = classify_request("help me with thermodynamics homework")
    assert result is None

def test_required_inputs_populated():
    result = classify_request("design a shell and tube heat exchanger")
    assert "required_inputs" in result
    assert "Q_duty" in result["required_inputs"]

def test_user_inputs_extracted():
    result = classify_request("heat exchanger with hot inlet 120C and hot outlet 60C")
    assert result["user_inputs"].get("T_hot_in") == 120.0 or result["user_inputs"].get("T_hot_out") == 60.0

from cheme_brain.agents.base import Finding, AgentResult
from cheme_brain.orchestrator import run_gap_check

def test_gap_check_passes_when_all_inputs_resolved():
    domain_dict = {
        "required_inputs": ["T_hot_in", "Q_duty"],
        "user_inputs": {"T_hot_in": 120.0},
    }
    findings = [
        Finding(item="Q_duty", type="value", value="1500000", units="W", source="user", confidence="high")
    ]
    result = run_gap_check(domain_dict, findings)
    assert result["dof"] == 0
    assert result["status"] == "pass"

def test_gap_check_fails_when_variable_missing():
    domain_dict = {
        "required_inputs": ["T_hot_in", "Q_duty", "U_overall"],
        "user_inputs": {"T_hot_in": 120.0},
    }
    findings = [
        Finding(item="Q_duty", type="value", value="1500000", units="W", source="user", confidence="high")
    ]
    result = run_gap_check(domain_dict, findings)
    assert result["dof"] > 0
    assert result["status"] == "fail"
    assert "U_overall" in result["missing"]

def test_gap_check_low_confidence_does_not_resolve():
    domain_dict = {
        "required_inputs": ["U_overall"],
        "user_inputs": {},
    }
    findings = [
        Finding(item="U_overall", type="value", value="500", units="W/m2K", source="guess", confidence="low")
    ]
    result = run_gap_check(domain_dict, findings)
    assert result["dof"] > 0  # low confidence does not count as resolved

def test_gap_check_btw_callout_included():
    domain_dict = {
        "required_inputs": ["MDEA_loading"],
        "user_inputs": {},
    }
    findings = []
    result = run_gap_check(domain_dict, findings)
    assert result["status"] == "fail"
    assert len(result["missing"]) > 0

def test_gap_check_equation_type_reduces_dof():
    """
    An equation finding tagged type='equation' with unknowns_resolved=2
    reduces DOF by (2 - 1) = 1 per standard DOF counting.
    """
    domain_dict = {
        "required_inputs": ["T_hot_out", "LMTD"],  # 2 unknowns
        "user_inputs": {},
    }
    findings = [
        Finding(item="LMTD_equation", type="equation",
                value="LMTD = (dT1-dT2)/ln(dT1/dT2)",
                units="", source="Kern Ch.3", confidence="high")
    ]
    # Without equation: DOF = 2. With equation (unknowns_resolved=2): DOF = 2 - 1 = 1
    result = run_gap_check(domain_dict, findings, equation_unknowns={"LMTD_equation": 2})
    assert result["dof"] == 1
