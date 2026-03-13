import subprocess
from unittest.mock import patch, MagicMock
from cheme_brain.agents.notebooklm_connector import ask, NotebookLMError

def test_ask_returns_stdout_on_success():
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = "The overall heat transfer coefficient is typically 800-1200 W/m2K for liquid-liquid service."
    with patch("subprocess.run", return_value=mock_result):
        result = ask("What is the typical U for amine heat exchangers?", "cheme-core-textbooks")
    assert "heat transfer" in result.lower()

def test_ask_raises_on_nonzero_returncode():
    mock_result = MagicMock()
    mock_result.returncode = 1
    mock_result.stdout = "Some error"
    with patch("subprocess.run", return_value=mock_result):
        try:
            ask("test question", "cheme-core-textbooks")
            assert False, "Should have raised"
        except NotebookLMError:
            pass

def test_ask_raises_on_access_request_sentinel():
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = "NotebookLM Access Request — you don't have permission"
    with patch("subprocess.run", return_value=mock_result):
        try:
            ask("test question", "cheme-core-textbooks")
            assert False, "Should have raised"
        except NotebookLMError:
            pass

def test_ask_raises_on_could_not_find_query_input():
    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = "Could not find query input on page"
    with patch("subprocess.run", return_value=mock_result):
        try:
            ask("test question", "cheme-core-textbooks")
            assert False, "Should have raised"
        except NotebookLMError:
            pass
