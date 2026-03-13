"""Example Hunter — searches GitHub for worked ChemE examples."""
import requests
from cheme_brain.agents.base import AgentResult, Finding, Gap

_REPOS = ["jkitchin/pycse", "jjkantor/ChE30324", "APMonitor/engineering-course"]
_DOMAIN_KEYWORDS = {
    "heat_exchanger": "heat exchanger shell tube LMTD",
    "packed_column":  "absorption column packed packing HTU NTU",
    "pump":           "centrifugal pump NPSH head curve",
    "vessel":         "knockout drum separator vessel sizing",
}


def _search_github(query: str) -> list:
    try:
        resp = requests.get(
            "https://api.github.com/search/code",
            params={"q": f"{query} language:python language:jupyter-notebook", "per_page": 5},
            headers={"Accept": "application/vnd.github.v3+json"},
            timeout=15,
        )
        if resp.status_code == 200:
            return resp.json().get("items", [])
    except Exception:
        pass
    return []


def run(domain_dict: dict) -> AgentResult:
    domain = domain_dict.get("domain", "")
    keyword = _DOMAIN_KEYWORDS.get(domain, domain)
    items = _search_github(keyword)

    if not items:
        return AgentResult(agent="example_hunter", status="gap", findings=[],
                           gaps=[Gap(item="worked_example", reason="no GitHub results found")])

    findings = [
        Finding(
            item="worked_example",
            type="example",
            value=item.get("html_url", ""),
            units="",
            source=f"GitHub: {item.get('repository', {}).get('full_name', 'unknown')}",
            confidence="low"
        )
        for item in items[:3]
    ]
    return AgentResult(agent="example_hunter", status="ok", findings=findings, gaps=[])
