"""Ouroboros inner loop: evaluate CalcResult constraints → verdict."""
from dataclasses import dataclass, field
from typing import List
from cheme_brain.calc.base import CalcResult


@dataclass
class VerifyResult:
    verdict: str          # "PASS" | "FAIL" | "HARD_STOP"
    hard_stop: bool
    redesign_hints: List[str] = field(default_factory=list)


def check(calc: CalcResult) -> VerifyResult:
    """
    Walk constraints in priority order:
      1. Any HARD_STOP → verdict = HARD_STOP immediately
      2. Any FAIL → verdict = FAIL
      3. Otherwise → PASS

    Collects all non-empty redesign_hints from failing constraints.
    """
    hints = []
    has_fail = False
    has_hard_stop = False

    for c in calc.constraints:
        if c.status == "HARD_STOP":
            has_hard_stop = True
            if c.redesign_hint:
                hints.append(c.redesign_hint)
        elif c.status == "FAIL":
            has_fail = True
            if c.redesign_hint:
                hints.append(c.redesign_hint)

    if has_hard_stop:
        return VerifyResult(verdict="HARD_STOP", hard_stop=True, redesign_hints=hints)
    if has_fail:
        return VerifyResult(verdict="FAIL", hard_stop=False, redesign_hints=hints)
    return VerifyResult(verdict="PASS", hard_stop=False, redesign_hints=[])
