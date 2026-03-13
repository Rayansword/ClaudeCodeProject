"""Phase 5 report renderer — 7-block markdown output."""
from typing import List, Optional
from cheme_brain.agents.base import Finding, Gap
from cheme_brain.calc.base import CalcResult
from cheme_brain.verify.checker import VerifyResult


def render(
    request: str,
    inputs: dict,
    findings: List[Finding],
    calc: CalcResult,
    verify: VerifyResult,
    gaps: Optional[List[Gap]] = None,
) -> str:
    """
    Render a 7-block markdown report from ChemE Brain pipeline outputs.

    Blocks:
      1. Request Summary
      2. Inputs Received
      3. Source Findings
      4. Calculation Steps
      5. Outputs
      6. Constraint Check
      7. Verdict + Redesign Hints (+ Gaps if any)
    """
    gaps = gaps or []
    lines = []

    # Block 1: Request
    lines += [f"# ChemE Brain Report", f"", f"## 1. Request", f"", f"> {request}", f""]

    # Block 2: Inputs
    lines += [f"## 2. Inputs Received", f""]
    for k, v in inputs.items():
        lines.append(f"- **{k}**: {v}")
    lines.append("")

    # Block 3: Source Findings
    lines += [f"## 3. Source Findings", f""]
    if findings:
        lines.append("| Item | Value | Units | Source | Confidence |")
        lines.append("|------|-------|-------|--------|-----------|")
        for f in findings:
            lines.append(f"| {f.item} | {f.value} | {f.units} | {f.source} | {f.confidence} |")
    else:
        lines.append("_No findings from research agents._")
    lines.append("")

    # Block 4: Calculation Steps
    lines += [f"## 4. Calculation Steps", f""]
    for s in calc.steps:
        lines.append(f"### {s.name}")
        lines.append(f"**Equation:** `{s.equation}`")
        lines.append(f"**Result:** {s.result:.4g} {s.units}")
        lines.append(f"**Reference:** {s.reference}")
        lines.append("")

    # Block 5: Outputs
    lines += [f"## 5. Outputs", f""]
    if calc.outputs:
        lines.append("| Parameter | Value | Units |")
        lines.append("|-----------|-------|-------|")
        for k, v in calc.outputs.items():
            lines.append(f"| {k} | {v['value']:.4g} | {v['units']} |")
    else:
        lines.append("_No computed outputs._")
    lines.append("")

    # Block 6: Constraint Check
    lines += [f"## 6. Constraint Check", f""]
    if calc.constraints:
        lines.append("| Constraint | Status | Actual | Limit | Hint |")
        lines.append("|-----------|--------|--------|-------|------|")
        for c in calc.constraints:
            lines.append(f"| {c.name} | {c.status} | {c.actual:.4g} | {c.limit:.4g} | {c.redesign_hint} |")
    else:
        lines.append("_No constraints defined._")
    lines.append("")

    # Block 7: Verdict
    verdict_emoji = {"PASS": "✅", "FAIL": "⚠️", "HARD_STOP": "🛑"}.get(verify.verdict, "❓")
    lines += [f"## 7. Verdict", f"", f"**{verdict_emoji} {verify.verdict}**", f""]
    if verify.redesign_hints:
        lines.append("**Redesign required:**")
        for hint in verify.redesign_hints:
            lines.append(f"- {hint}")
        lines.append("")

    # Gaps (if any)
    if gaps:
        lines += [f"## Gaps & Notes", f""]
        for g in gaps:
            btw = f" — _{g.btw_book}_" if g.btw_book else ""
            lines.append(f"- **{g.item}**: {g.reason}{btw}")
        lines.append("")

    return "\n".join(lines)
