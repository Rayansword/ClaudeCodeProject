"""
Source Researcher — queries NotebookLM (Tier 1), falls back to Drive (Tier 2).
Returns AgentResult with findings parsed from text answers.
"""
import re
from cheme_brain.agents.base import AgentResult, Finding, Gap
from cheme_brain.agents.notebooklm_connector import ask as _notebooklm_ask, NotebookLMError
from cheme_brain.agents import drive_connector as _drive

# Spec §2.2: active auth is rayansword10@gmail.com → notebook 057b7e3f
NOTEBOOK_ID = "057b7e3f-fab2-45b3-8528-ed5bf5088694"


def _drive_search(query: str) -> str:
    return _drive.search(query)


def _parse_findings(text: str, domain_dict: dict, source_label: str) -> list:
    """
    Heuristic parser: extract numeric values near required_input keywords.
    Confidence is "medium" for NotebookLM answers (source-grounded), "low" for Drive text.
    """
    confidence = "medium" if "NotebookLM" in source_label else "low"
    findings = []
    for item in domain_dict.get("required_inputs", []):
        pattern = rf"{re.escape(item.replace('_', '[_ ]'))}.{{0,80}}?([\d.]+)\s*([A-Za-z°/²µ]+)"
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            findings.append(Finding(
                item=item, type="value",
                value=m.group(1), units=m.group(2),
                source=source_label,
                confidence=confidence
            ))
    return findings


def run(domain_dict: dict) -> AgentResult:
    query = f"{domain_dict['domain']} {domain_dict['equipment']} design equations correlations"
    text = ""
    source_ok = False
    source_label = ""

    # Tier 1: NotebookLM
    try:
        text = _notebooklm_ask(query, NOTEBOOK_ID)
        source_label = f"NotebookLM:{NOTEBOOK_ID[:8]}"
        source_ok = True
    except NotebookLMError:
        pass

    # Tier 2: Drive fallback
    if not source_ok:
        text = _drive_search(query)
        source_label = "Drive MCP"
        source_ok = bool(text)

    if not source_ok:
        return AgentResult(agent="source_researcher", status="error", findings=[], gaps=[])

    findings = _parse_findings(text, domain_dict, source_label)
    status = "ok" if findings else "gap"
    return AgentResult(agent="source_researcher", status=status, findings=findings, gaps=[])
