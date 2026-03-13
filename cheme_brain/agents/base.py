from dataclasses import dataclass, field
from typing import List


@dataclass
class Finding:
    item: str        # matches required_inputs key or tagged type:equation
    type: str        # "value" | "equation" | "standard" | "example"
    value: str       # numeric string or equation text
    units: str       # SI/process units; empty string if equation
    source: str      # e.g. "Kern Ch.3", "NIST/H2O"
    confidence: str  # "high" | "medium" | "low"


@dataclass
class Gap:
    item: str
    reason: str
    btw_book: str = ""


@dataclass
class AgentResult:
    agent: str    # "source_researcher" | "property_fetcher" | "standards_checker" | "example_hunter"
    status: str   # "ok" | "gap" | "error" | "timeout"
    findings: List[Finding] = field(default_factory=list)
    gaps: List[Gap] = field(default_factory=list)


_CONFIDENCE_RANK = {"high": 2, "medium": 1, "low": 0}


def confidence_rank(confidence: str) -> int:
    return _CONFIDENCE_RANK.get(confidence, -1)


def deduplicate_findings(findings: List[Finding]) -> List[Finding]:
    """Keep highest-confidence finding per item key."""
    best: dict[str, Finding] = {}
    for f in findings:
        if f.item not in best or confidence_rank(f.confidence) > confidence_rank(best[f.item].confidence):
            best[f.item] = f
    return list(best.values())
