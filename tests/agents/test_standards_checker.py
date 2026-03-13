from cheme_brain.agents.standards_checker import run

def test_returns_tema_for_heat_exchanger():
    result = run({"domain": "heat_exchanger", "equipment": "shell_and_tube",
                  "required_inputs": [], "user_inputs": {}})
    assert result.agent == "standards_checker"
    tema_findings = [f for f in result.findings if "TEMA" in f.source]
    assert len(tema_findings) > 0

def test_returns_api_for_vessel():
    result = run({"domain": "vessel", "equipment": "knockout_drum",
                  "required_inputs": [], "user_inputs": {}})
    findings_sources = [f.source for f in result.findings]
    assert any("API" in s for s in findings_sources)
