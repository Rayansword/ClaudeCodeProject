from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class Step:
    name: str         # equation name, e.g. "Log Mean Temperature Difference"
    equation: str     # symbolic form, e.g. "LMTD = (dT1 - dT2) / ln(dT1/dT2)"
    variables: Dict[str, Dict[str, Any]]  # {symbol: {value, units, description}}
    result: float
    units: str
    reference: str    # e.g. "Kern (1950) Process Heat Transfer, Ch. 3"


@dataclass
class ConstraintResult:
    name: str
    status: str        # "pass" | "fail" | "hard_stop"
    actual: float
    limit: float
    redesign_hint: str  # empty string if pass or hard_stop


@dataclass
class CalcResult:
    steps: List[Step] = field(default_factory=list)
    outputs: Dict[str, Dict[str, Any]] = field(default_factory=dict)  # {key: {value, units}}
    constraints: List[ConstraintResult] = field(default_factory=list)
