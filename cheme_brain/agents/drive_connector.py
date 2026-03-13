"""
Drive connector — calls MCP google-drive tools.

In tests: _mcp_search and _get_file_text are patched.
In production (Claude Code session): patch these before calling orchestrator:
    import cheme_brain.agents.drive_connector as dc
    dc._mcp_search = lambda q: <actual MCP call result>
    dc._get_file_text = lambda file_id: <actual MCP call result>
"""
from typing import List, Optional

TEXTBOOK_FOLDER = "1IH-qm26Nr438x-_ZpokHeqLnumeKsmC9"
SENIOR_DESIGN_FOLDER = "1_Pie7ARfICNH2Y_o3G17XesMKn8RZT7M"
MAX_CHARS = 8000
MAX_FILES = 3


def _mcp_search(query: str) -> list:
    """Placeholder — must be patched in production with actual MCP call."""
    return []


def _get_file_text(file_id: str) -> str:
    """Placeholder — must be patched in production with actual MCP call."""
    return ""


def search(query: str, folder_id: Optional[str] = None) -> str:
    """
    Search Drive for query, retrieve text of top MAX_FILES results.
    Returns combined text truncated to MAX_CHARS.
    """
    results = _mcp_search(query)
    if not results:
        return ""

    if folder_id:
        results = [r for r in results if r.get("parents", [None])[0] == folder_id]

    texts = []
    total = 0
    separator = "\n---\n"
    for item in results[:MAX_FILES]:
        text = _get_file_text(item["id"])
        # Account for separator length if not first text
        sep_len = len(separator) if texts else 0
        remaining = MAX_CHARS - total - sep_len
        if remaining <= 0:
            break
        chunk = text[:remaining]
        texts.append(chunk)
        total += len(chunk) + sep_len

    return separator.join(texts)
