from unittest.mock import patch
from cheme_brain.agents.drive_connector import search

MOCK_SEARCH_RESULTS = [
    {"id": "file1", "name": "Kern Process Heat Transfer.pdf", "mimeType": "application/pdf"},
    {"id": "file2", "name": "Coulson Richardson Vol1.pdf", "mimeType": "application/pdf"},
]
MOCK_FILE_TEXT = "The overall heat transfer coefficient U for shell-and-tube exchangers is 800-1200 W/m2K."

def test_search_returns_combined_text():
    with patch("cheme_brain.agents.drive_connector._mcp_search", return_value=MOCK_SEARCH_RESULTS), \
         patch("cheme_brain.agents.drive_connector._get_file_text", return_value=MOCK_FILE_TEXT):
        result = search("heat transfer coefficient amine")
    assert "heat transfer coefficient" in result.lower()

def test_search_truncates_to_8000_chars():
    long_text = "x" * 5000
    with patch("cheme_brain.agents.drive_connector._mcp_search", return_value=MOCK_SEARCH_RESULTS * 3), \
         patch("cheme_brain.agents.drive_connector._get_file_text", return_value=long_text):
        result = search("anything")
    assert len(result) <= 8000

def test_search_returns_empty_on_no_results():
    with patch("cheme_brain.agents.drive_connector._mcp_search", return_value=[]):
        result = search("query with no results")
    assert result == ""
