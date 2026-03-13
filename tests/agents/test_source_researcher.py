from unittest.mock import patch
from cheme_brain.agents.source_researcher import run
from cheme_brain.agents.notebooklm_connector import NotebookLMError

MOCK_NLM_ANSWER = """
The overall heat transfer coefficient U for shell-and-tube heat exchangers handling
liquid amine service is typically 800-1200 W/m2K (Kern, Process Heat Transfer, Ch.7).
The LMTD correction factor Ft for a 1-2 exchanger is approximately 0.85-0.95.
"""

MOCK_DRIVE_TEXT = "Fouling factors for amine service: Rf = 0.000176 m2K/W (TEMA)"

def test_run_returns_agent_result():
    with patch("cheme_brain.agents.source_researcher._notebooklm_ask", return_value=MOCK_NLM_ANSWER), \
         patch("cheme_brain.agents.source_researcher._drive_search", return_value=""):
        result = run({"domain": "heat_exchanger", "equipment": "shell_and_tube",
                      "required_inputs": ["U_overall"], "user_inputs": {}})
    assert result.agent == "source_researcher"
    assert result.status in ("ok", "gap")

def test_run_falls_back_to_drive_on_notebooklm_error():
    with patch("cheme_brain.agents.source_researcher._notebooklm_ask",
               side_effect=NotebookLMError("auth failed")), \
         patch("cheme_brain.agents.source_researcher._drive_search", return_value=MOCK_DRIVE_TEXT):
        result = run({"domain": "heat_exchanger", "equipment": "shell_and_tube",
                      "required_inputs": ["Rf_amine"], "user_inputs": {}})
    assert result.status != "error"  # fallback succeeded

def test_run_returns_error_on_both_failing():
    with patch("cheme_brain.agents.source_researcher._notebooklm_ask",
               side_effect=NotebookLMError("fail")), \
         patch("cheme_brain.agents.source_researcher._drive_search", return_value=""):
        result = run({"domain": "heat_exchanger", "equipment": "shell_and_tube",
                      "required_inputs": ["U_overall"], "user_inputs": {}})
    assert result.status == "error"
