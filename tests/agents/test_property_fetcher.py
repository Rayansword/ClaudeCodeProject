from unittest.mock import patch
from cheme_brain.agents.property_fetcher import run

def test_run_returns_agent_result():
    with patch("cheme_brain.agents.property_fetcher._fetch_nist", return_value={"Cp": 4.18, "units": "kJ/kgK"}):
        result = run({"domain": "heat_exchanger", "equipment": "shell_and_tube",
                      "required_inputs": ["Cp_hot"], "user_inputs": {"fluid_hot": "water"}})
    assert result.agent == "property_fetcher"

def test_run_returns_gap_for_unknown_fluid():
    with patch("cheme_brain.agents.property_fetcher._fetch_nist", return_value={}):
        result = run({"domain": "heat_exchanger", "equipment": "shell_and_tube",
                      "required_inputs": ["Cp_hot"], "user_inputs": {"fluid_hot": "unobtanium"}})
    assert result.status == "gap"
