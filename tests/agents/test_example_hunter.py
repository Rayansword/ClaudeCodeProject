from unittest.mock import patch
from cheme_brain.agents.example_hunter import run

MOCK_GITHUB_RESPONSE = [
    {"name": "heat_exchanger_design.ipynb", "html_url": "https://github.com/jkitchin/pycse/blob/master/...",
     "repository": {"full_name": "jkitchin/pycse"}}
]

def test_run_returns_agent_result():
    with patch("cheme_brain.agents.example_hunter._search_github", return_value=MOCK_GITHUB_RESPONSE):
        result = run({"domain": "heat_exchanger", "equipment": "shell_and_tube",
                      "required_inputs": [], "user_inputs": {}})
    assert result.agent == "example_hunter"

def test_run_returns_gap_on_no_results():
    with patch("cheme_brain.agents.example_hunter._search_github", return_value=[]):
        result = run({"domain": "heat_exchanger", "equipment": "shell_and_tube",
                      "required_inputs": [], "user_inputs": {}})
    assert result.status == "gap"
