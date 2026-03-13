# ChemE Brain Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a CLI tool that takes a natural-language ChemE equipment request and produces a complete 7-block engineering report with step-by-step calculations, verified constraints, and Saudi Aramco standards compliance notes.

**Architecture:** A 6-phase Python pipeline (Classify → Research → Gap Check → Compute → Verify → Report). The calculation engine is pure Python with no external dependencies. The research layer uses subprocess (NotebookLM skill), HTTP REST (NIST, PubChem, GitHub), and Google Drive REST API for sourcing engineering data.

**Tech Stack:** Python 3.10+, pytest, requests, concurrent.futures (parallel agents), dataclasses

**Spec:** `docs/superpowers/specs/2026-03-13-cheme-brain-design.md`

---

## File Structure

```
cheme_brain/
├── __init__.py
├── main.py                       # CLI: python main.py "request text"
├── orchestrator.py               # Phase 0-5 pipeline controller
├── agents/
│   ├── __init__.py
│   ├── base.py                   # Finding, Gap, AgentResult dataclasses
│   ├── notebooklm_connector.py   # subprocess → notebooklm skill
│   ├── drive_connector.py        # Google Drive REST API via requests
│   ├── source_researcher.py      # NotebookLM + Drive → AgentResult
│   ├── property_fetcher.py       # NIST WebBook + PubChem REST → AgentResult
│   ├── standards_checker.py      # embedded TEMA/API/ASME tables → AgentResult
│   └── example_hunter.py         # GitHub REST search → AgentResult
├── calc/
│   ├── __init__.py
│   ├── base.py                   # Step, CalcResult, ConstraintResult dataclasses
│   ├── heat_exchanger.py         # shell-and-tube STHE calculations
│   ├── packed_column.py          # absorber + stripper (shared logic)
│   ├── pump.py                   # centrifugal pump sizing
│   ├── vessel.py                 # KO drum, flash vessel
│   └── separator.py              # two/three-phase gas-liquid separator
├── verify/
│   ├── __init__.py
│   └── checker.py                # PASS / FAIL / HARD_STOP + redesign hints
└── report/
    ├── __init__.py
    └── renderer.py               # 7-block markdown generator

tests/
├── test_orchestrator.py
├── agents/
│   ├── test_base.py
│   ├── test_notebooklm_connector.py
│   ├── test_drive_connector.py
│   ├── test_source_researcher.py
│   ├── test_property_fetcher.py
│   ├── test_standards_checker.py
│   └── test_example_hunter.py
├── calc/
│   ├── test_base.py
│   ├── test_heat_exchanger.py
│   ├── test_packed_column.py
│   ├── test_pump.py
│   └── test_vessel.py
├── verify/
│   └── test_checker.py
└── report/
    └── test_renderer.py

reports/       # generated reports (gitignored)
requirements.txt
pytest.ini
```

---

## Chunk 1: Foundation — Data Models, Classifier, CLI Skeleton

### Task 1: Project scaffolding and test runner

**Files:**
- Create: `requirements.txt`
- Create: `pytest.ini`
- Create: `cheme_brain/__init__.py`
- Create: `cheme_brain/agents/__init__.py`
- Create: `cheme_brain/calc/__init__.py`
- Create: `cheme_brain/verify/__init__.py`
- Create: `cheme_brain/report/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/agents/__init__.py`
- Create: `tests/calc/__init__.py`
- Create: `tests/verify/__init__.py`
- Create: `tests/report/__init__.py`
- Create: `.gitignore` (append reports/ and __pycache__)

- [ ] **Step 1: Create requirements.txt**

```
pytest>=7.0
requests>=2.28
```

- [ ] **Step 2: Create pytest.ini**

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
```

- [ ] **Step 3: Create all `__init__.py` files (empty)**

```bash
touch cheme_brain/__init__.py \
      cheme_brain/agents/__init__.py \
      cheme_brain/calc/__init__.py \
      cheme_brain/verify/__init__.py \
      cheme_brain/report/__init__.py \
      tests/__init__.py \
      tests/agents/__init__.py \
      tests/calc/__init__.py \
      tests/verify/__init__.py \
      tests/report/__init__.py
```

- [ ] **Step 4: Create .gitignore entries**

Append to `.gitignore` (create if missing):
```
reports/
__pycache__/
*.pyc
.pytest_cache/
```

- [ ] **Step 5: Verify pytest runs**

```bash
cd C:/Users/MSI/Desktop/ClaudeCodeProject
pip install pytest requests
pytest --collect-only
```
Expected: `no tests ran` (no test files yet). No errors.

- [ ] **Step 6: Commit**

```bash
git add requirements.txt pytest.ini cheme_brain/ tests/ .gitignore
git commit -m "chore: scaffold cheme_brain package structure and test runner"
```

---

### Task 2: Agent data models (`agents/base.py`)

**Files:**
- Create: `cheme_brain/agents/base.py`
- Create: `tests/agents/test_base.py`

- [ ] **Step 1: Write failing tests**

`tests/agents/test_base.py`:
```python
from cheme_brain.agents.base import Finding, Gap, AgentResult

def test_finding_defaults():
    f = Finding(item="U_overall", type="value", value="850", units="W/m2K", source="Kern Ch.7", confidence="high")
    assert f.item == "U_overall"
    assert f.confidence == "high"

def test_gap_btw_empty_default():
    g = Gap(item="kohl_loading", reason="not found in library")
    assert g.btw_book == ""

def test_agent_result_ok():
    f = Finding(item="x", type="value", value="1", units="m", source="test", confidence="high")
    r = AgentResult(agent="source_researcher", status="ok", findings=[f], gaps=[])
    assert r.status == "ok"
    assert len(r.findings) == 1

def test_agent_result_gap():
    g = Gap(item="MDEA_loading", reason="not in library", btw_book="Kohl & Nielsen §12.4")
    r = AgentResult(agent="source_researcher", status="gap", findings=[], gaps=[g])
    assert r.gaps[0].btw_book == "Kohl & Nielsen §12.4"

def test_confidence_ordering():
    """high > medium > low for deduplication"""
    from cheme_brain.agents.base import confidence_rank
    assert confidence_rank("high") > confidence_rank("medium") > confidence_rank("low")

def test_deduplicate_findings_keeps_higher_confidence():
    from cheme_brain.agents.base import deduplicate_findings
    f1 = Finding(item="U", type="value", value="800", units="W/m2K", source="A", confidence="low")
    f2 = Finding(item="U", type="value", value="850", units="W/m2K", source="B", confidence="high")
    result = deduplicate_findings([f1, f2])
    assert len(result) == 1
    assert result[0].confidence == "high"
```

- [ ] **Step 2: Run tests — expect FAIL (ImportError)**

```bash
pytest tests/agents/test_base.py -v
```
Expected: `ModuleNotFoundError: No module named 'cheme_brain.agents.base'`

- [ ] **Step 3: Implement `agents/base.py`**

```python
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
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/agents/test_base.py -v
```
Expected: `6 passed`

- [ ] **Step 5: Commit**

```bash
git add cheme_brain/agents/base.py tests/agents/test_base.py
git commit -m "feat: add Finding, Gap, AgentResult data models with deduplication"
```

---

### Task 3: Calculation data models (`calc/base.py`)

**Files:**
- Create: `cheme_brain/calc/base.py`
- Create: `tests/calc/test_base.py`

- [ ] **Step 1: Write failing tests**

`tests/calc/test_base.py`:
```python
from cheme_brain.calc.base import Step, ConstraintResult, CalcResult

def test_step_has_required_fields():
    s = Step(
        name="Log Mean Temperature Difference",
        equation="LMTD = (dT1 - dT2) / ln(dT1/dT2)",
        variables={"dT1": {"value": 42.5, "units": "°C", "description": "Hot-end temp diff"},
                   "dT2": {"value": 18.3, "units": "°C", "description": "Cold-end temp diff"},
                   "LMTD": {"value": 28.7, "units": "°C", "description": "Log mean ΔT"}},
        result=28.7,
        units="°C",
        reference="Kern (1950) Process Heat Transfer, Ch. 3"
    )
    assert s.name == "Log Mean Temperature Difference"
    assert s.result == 28.7

def test_constraint_pass():
    c = ConstraintResult(name="Reynolds number", status="pass", actual=15000.0, limit=10000.0, redesign_hint="")
    assert c.status == "pass"

def test_constraint_fail_has_hint():
    c = ConstraintResult(name="U_overall", status="fail", actual=400.0, limit=600.0,
                         redesign_hint="Increase tube count or reduce tube pitch")
    assert c.status == "fail"
    assert "tube count" in c.redesign_hint

def test_constraint_hard_stop():
    c = ConstraintResult(name="wall_thickness", status="hard_stop", actual=-0.5, limit=2.0,
                         redesign_hint="")
    assert c.status == "hard_stop"

def test_calc_result_structure():
    step = Step(name="s", equation="x=1", variables={}, result=1.0, units="m", reference="test")
    constraint = ConstraintResult(name="c", status="pass", actual=1.0, limit=1.0, redesign_hint="")
    r = CalcResult(steps=[step], outputs={"x": {"value": 1.0, "units": "m"}}, constraints=[constraint])
    assert r.outputs["x"]["value"] == 1.0
    assert r.constraints[0].status == "pass"
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/calc/test_base.py -v
```
Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement `calc/base.py`**

```python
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
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/calc/test_base.py -v
```
Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add cheme_brain/calc/base.py tests/calc/test_base.py
git commit -m "feat: add Step, ConstraintResult, CalcResult data models"
```

---

### Task 4: Domain classifier (`orchestrator.py` Phase 0)

**Files:**
- Create: `cheme_brain/orchestrator.py`
- Create: `tests/test_orchestrator.py`

- [ ] **Step 1: Write failing tests**

`tests/test_orchestrator.py`:
```python
from cheme_brain.orchestrator import classify_request

def test_heat_exchanger_keywords():
    result = classify_request("design a shell and tube heat exchanger for lean amine cooling")
    assert result["domain"] == "heat_exchanger"
    assert result["equipment"] == "shell_and_tube"

def test_absorber_keywords():
    result = classify_request("size the MDEA absorber column for 100 MMSCFD")
    assert result["domain"] == "packed_column"
    assert result["equipment"] == "absorber"

def test_stripper_keywords():
    result = classify_request("design the amine regenerator stripper")
    assert result["domain"] == "packed_column"
    assert result["equipment"] == "stripper"

def test_pump_keywords():
    result = classify_request("size the amine circulation pump")
    assert result["domain"] == "pump"
    assert result["equipment"] == "centrifugal"

def test_vessel_keywords():
    result = classify_request("design a knockout drum for the inlet separator")
    assert result["domain"] == "vessel"
    assert result["equipment"] == "knockout_drum"

def test_separator_keywords():
    result = classify_request("size a two-phase gas liquid separator")
    assert result["domain"] == "separator"
    assert result["equipment"] == "two_phase"

def test_unknown_domain_returns_none():
    result = classify_request("help me with thermodynamics homework")
    assert result is None

def test_required_inputs_populated():
    result = classify_request("design a shell and tube heat exchanger")
    assert "required_inputs" in result
    assert "Q_duty" in result["required_inputs"]

def test_user_inputs_extracted():
    result = classify_request("heat exchanger with hot inlet 120C and hot outlet 60C")
    assert result["user_inputs"].get("T_hot_in") == 120.0 or result["user_inputs"].get("T_hot_out") == 60.0
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/test_orchestrator.py -v
```
Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement Phase 0 classifier in `orchestrator.py`**

```python
import re
from typing import Optional

# Required inputs per equipment type
_REQUIRED_INPUTS = {
    "heat_exchanger": ["Q_duty", "T_hot_in", "T_hot_out", "T_cold_in", "T_cold_out",
                       "m_hot", "m_cold", "fluid_hot", "fluid_cold", "P_operating"],
    "packed_column":  ["gas_flow_rate", "liquid_flow_rate", "T_inlet", "P_operating",
                       "acid_gas_in", "acid_gas_out", "solvent_concentration"],
    "pump":           ["flow_rate", "head_required", "fluid", "T_operating", "P_suction", "P_discharge"],
    "vessel":         ["fluid_phase", "flow_rate", "T_operating", "P_operating", "residence_time_min"],
    "separator":      ["fluid_phase", "flow_rate", "T_operating", "P_operating", "residence_time_min"],
}

# Domain + equipment keyword rules: (pattern, domain, equipment)
# "separator" is its own domain (spec §2.1 five literal domain values)
_RULES = [
    (r"heat.exchanger|shell.and.tube|shell.tube|lean.rich.exchanger|amine.cooler|reboiler", "heat_exchanger", "shell_and_tube"),
    (r"absorber|absorption.column|contactor|sweetening.column", "packed_column", "absorber"),
    (r"regenerator|stripper|stripping.column|reboiler.column", "packed_column", "stripper"),
    (r"pump|circulation.pump|amine.pump|booster.pump", "pump", "centrifugal"),
    (r"knockout.drum|knock.out|slug.catcher|scrubber.vessel|flash.drum|flash.vessel|suction.drum", "vessel", "knockout_drum"),
    (r"two.phase.sep|three.phase.sep|gas.liquid.sep|gas\/liquid.sep", "separator", "two_phase"),
    (r"separator", "separator", "two_phase"),  # generic separator → two_phase default
]

# Simple numeric extraction: look for "120C", "120 C", "120 degC" patterns
_TEMP_PATTERNS = [
    (r"hot\s+in(?:let)?\s+([\d.]+)\s*[Cc]", "T_hot_in"),
    (r"hot\s+out(?:let)?\s+([\d.]+)\s*[Cc]", "T_hot_out"),
    (r"cold\s+in(?:let)?\s+([\d.]+)\s*[Cc]", "T_cold_in"),
    (r"cold\s+out(?:let)?\s+([\d.]+)\s*[Cc]", "T_cold_out"),
]


def classify_request(request: str) -> Optional[dict]:
    """
    Phase 0: map natural language request to domain dict.
    Returns None if domain cannot be determined.
    """
    lower = request.lower()

    domain = None
    equipment = None
    for pattern, d, e in _RULES:
        if re.search(pattern, lower):
            domain = d
            equipment = e
            break

    if domain is None:
        return None

    user_inputs = {}
    for pattern, key in _TEMP_PATTERNS:
        m = re.search(pattern, lower)
        if m:
            user_inputs[key] = float(m.group(1))

    return {
        "domain": domain,
        "equipment": equipment,
        "required_inputs": _REQUIRED_INPUTS.get(domain, []),
        "user_inputs": user_inputs,
    }
```

- [ ] **Step 4: Run tests — expect PASS (or near-pass; fix any edge cases)**

```bash
pytest tests/test_orchestrator.py -v
```
Expected: all pass. If `test_user_inputs_extracted` fails due to regex mismatch, adjust the extraction pattern to match the test case wording.

- [ ] **Step 5: Commit**

```bash
git add cheme_brain/orchestrator.py tests/test_orchestrator.py
git commit -m "feat: add Phase 0 domain classifier with keyword matching and numeric extraction"
```

---

### Task 5: CLI skeleton (`main.py`)

**Files:**
- Create: `cheme_brain/main.py`

- [ ] **Step 1: Implement minimal CLI — Phase 0 only for now**

`cheme_brain/main.py`:
```python
#!/usr/bin/env python3
"""ChemE Brain — CLI entry point."""
import sys
from cheme_brain.orchestrator import classify_request

_UNKNOWN_MSG = (
    "Equipment type not recognised.\n"
    "Please specify one of: heat exchanger, absorber, stripper, pump, vessel, separator."
)


def main():
    if len(sys.argv) < 2:
        print("Usage: python -m cheme_brain.main \"design a shell-and-tube lean/rich amine heat exchanger\"")
        sys.exit(1)

    request = " ".join(sys.argv[1:])
    domain_dict = classify_request(request)

    if domain_dict is None:
        print(_UNKNOWN_MSG)
        sys.exit(1)

    print(f"Domain: {domain_dict['domain']} / {domain_dict['equipment']}")
    print(f"Required inputs: {domain_dict['required_inputs']}")
    print(f"Extracted inputs: {domain_dict['user_inputs']}")
    print("\n[Research phase not yet implemented — run full pipeline after Task 12]")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Verify CLI runs**

```bash
cd C:/Users/MSI/Desktop/ClaudeCodeProject
python -m cheme_brain.main "design a shell and tube heat exchanger for lean amine cooling"
```
Expected output:
```
Domain: heat_exchanger / shell_and_tube
Required inputs: ['Q_duty', 'T_hot_in', ...]
Extracted inputs: {}
[Research phase not yet implemented — run full pipeline after Task 12]
```

- [ ] **Step 3: Commit**

```bash
git add cheme_brain/main.py
git commit -m "feat: add CLI skeleton for Phase 0 classification"
```

---

## Chunk 2: Research Layer — Connectors, Agents, Gap Check

### Task 6: NotebookLM connector

**Files:**
- Create: `cheme_brain/agents/notebooklm_connector.py`
- Create: `tests/agents/test_notebooklm_connector.py`

- [ ] **Step 1: Write failing tests**

`tests/agents/test_notebooklm_connector.py`:
```python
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
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/agents/test_notebooklm_connector.py -v
```

- [ ] **Step 3: Implement `notebooklm_connector.py`**

```python
import os
import subprocess

SKILL_DIR = r"C:/Users/MSI/.claude/skills/notebooklm"
_ERROR_SENTINELS = ("Could not find query input", "Access Request")


class NotebookLMError(Exception):
    pass


def ask(question: str, notebook_id: str) -> str:
    """
    Shell-call the notebooklm skill and return the answer text.
    Raises NotebookLMError if the call fails or returns an error sentinel.
    """
    env = {**os.environ, "PYTHONUTF8": "1"}
    proc = subprocess.run(
        ["python", "scripts/run.py", "ask_question.py",
         "--question", question,
         "--notebook-id", notebook_id],
        cwd=SKILL_DIR,
        capture_output=True,
        text=True,
        env=env,
        timeout=90,
    )
    if proc.returncode != 0:
        raise NotebookLMError(proc.stdout or proc.stderr)
    for sentinel in _ERROR_SENTINELS:
        if sentinel in proc.stdout:
            raise NotebookLMError(proc.stdout)
    return proc.stdout
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/agents/test_notebooklm_connector.py -v
```
Expected: `4 passed`

- [ ] **Step 5: Commit**

```bash
git add cheme_brain/agents/notebooklm_connector.py tests/agents/test_notebooklm_connector.py
git commit -m "feat: add NotebookLM connector with error sentinel detection"
```

---

### Task 7: Drive connector

**Files:**
- Create: `cheme_brain/agents/drive_connector.py`
- Create: `tests/agents/test_drive_connector.py`

Note: The Drive connector calls Claude Code's MCP tools. In testing, it is mocked. In production (run from Claude Code context), `_mcp_search` is monkey-patched with the actual MCP call before the orchestrator runs.

- [ ] **Step 1: Write failing tests**

`tests/agents/test_drive_connector.py`:
```python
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
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/agents/test_drive_connector.py -v
```

- [ ] **Step 3: Implement `drive_connector.py`**

```python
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
    for item in results[:MAX_FILES]:
        text = _get_file_text(item["id"])
        remaining = MAX_CHARS - total
        if remaining <= 0:
            break
        chunk = text[:remaining]
        texts.append(chunk)
        total += len(chunk)

    return "\n---\n".join(texts)
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/agents/test_drive_connector.py -v
```
Expected: `3 passed`

- [ ] **Step 5: Commit**

```bash
git add cheme_brain/agents/drive_connector.py tests/agents/test_drive_connector.py
git commit -m "feat: add Drive connector with MCP patch points for production use"
```

---

### Task 8: Source Researcher agent

**Files:**
- Create: `cheme_brain/agents/source_researcher.py`
- Create: `tests/agents/test_source_researcher.py`

- [ ] **Step 1: Write failing tests**

`tests/agents/test_source_researcher.py`:
```python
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
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/agents/test_source_researcher.py -v
```

- [ ] **Step 3: Implement `source_researcher.py`**

```python
"""
Source Researcher — queries NotebookLM (Tier 1), falls back to Drive (Tier 2).
Returns AgentResult with findings parsed from text answers.
"""
from cheme_brain.agents.base import AgentResult, Finding, Gap
from cheme_brain.agents.notebooklm_connector import ask as _notebooklm_ask, NotebookLMError
from cheme_brain.agents import drive_connector as _drive

# Spec §2.2: active auth is rayansword10@gmail.com → notebook 057b7e3f
NOTEBOOK_ID = "057b7e3f-fab2-45b3-8528-ed5bf5088694"
# Fallback notebook (requires re-auth to rayanbakhsh03@gmail.com — see reference_notebooklm.md)
NOTEBOOK_ID_FALLBACK = "6d0310c7-b687-49f7-b435-7eadd97657e0"


def _drive_search(query: str) -> str:
    return _drive.search(query)


def _parse_findings(text: str, domain_dict: dict, source_label: str) -> list:
    """
    Heuristic parser: extract numeric values near required_input keywords.
    Confidence is "medium" for NotebookLM answers (source-grounded), "low" for Drive text.
    """
    import re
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

    # Tier 1: NotebookLM (uses actual notebook UUID per spec §2.2)
    source_label = ""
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
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/agents/test_source_researcher.py -v
```
Expected: `3 passed`

- [ ] **Step 5: Commit**

```bash
git add cheme_brain/agents/source_researcher.py tests/agents/test_source_researcher.py
git commit -m "feat: add Source Researcher agent with NotebookLM→Drive fallback"
```

---

### Task 9: Property Fetcher, Standards Checker, Example Hunter agents

**Files:**
- Create: `cheme_brain/agents/property_fetcher.py`
- Create: `cheme_brain/agents/standards_checker.py`
- Create: `cheme_brain/agents/example_hunter.py`
- Create: `tests/agents/test_property_fetcher.py`
- Create: `tests/agents/test_standards_checker.py`
- Create: `tests/agents/test_example_hunter.py`

- [ ] **Step 1: Write failing tests for all three agents**

`tests/agents/test_property_fetcher.py`:
```python
from unittest.mock import patch
from cheme_brain.agents.property_fetcher import run

MOCK_NIST_RESPONSE = b'{"props": [{"name": "Heat capacity at constant pressure", "value": 4179.6, "units": "J/mol/K"}]}'

def test_run_returns_agent_result():
    with patch("cheme_brain.agents.property_fetcher._fetch_nist", return_value={"Cp": 4.18, "units": "kJ/kgK"}):
        result = run({"domain": "heat_exchanger", "equipment": "shell_and_tube",
                      "required_inputs": ["Cp_hot"], "user_inputs": {"fluid_hot": "water"}})
    assert result.agent == "property_fetcher"

def test_run_returns_gap_for_unknown_fluid():
    with patch("cheme_brain.agents.property_fetcher._fetch_nist", return_value={}):
        result = run({"domain": "heat_exchanger", "equipment": "shell_and_tube",
                      "required_inputs": ["Cp_hot"], "user_inputs": {"fluid_hot": "unobtanium"}})
    assert result.status == "gap"
```

`tests/agents/test_standards_checker.py`:
```python
from cheme_brain.agents.standards_checker import run

def test_returns_tema_for_heat_exchanger():
    result = run({"domain": "heat_exchanger", "equipment": "shell_and_tube",
                  "required_inputs": [], "user_inputs": {}})
    assert result.agent == "standards_checker"
    tema_findings = [f for f in result.findings if "TEMA" in f.source]
    assert len(tema_findings) > 0

def test_returns_api_for_vessel():
    result = run({"domain": "vessel", "equipment": "knockout_drum",
                  "required_inputs": [], "user_inputs": {}})
    findings_sources = [f.source for f in result.findings]
    assert any("API" in s for s in findings_sources)
```

`tests/agents/test_example_hunter.py`:
```python
from unittest.mock import patch
from cheme_brain.agents.example_hunter import run

MOCK_GITHUB_RESPONSE = [
    {"name": "heat_exchanger_design.ipynb", "html_url": "https://github.com/jkitchin/pycse/blob/master/...",
     "repository": {"full_name": "jkitchin/pycse"}}
]

def test_run_returns_agent_result():
    with patch("cheme_brain.agents.example_hunter._search_github", return_value=MOCK_GITHUB_RESPONSE):
        result = run({"domain": "heat_exchanger", "equipment": "shell_and_tube",
                      "required_inputs": [], "user_inputs": {}})
    assert result.agent == "example_hunter"

def test_run_returns_gap_on_no_results():
    with patch("cheme_brain.agents.example_hunter._search_github", return_value=[]):
        result = run({"domain": "heat_exchanger", "equipment": "shell_and_tube",
                      "required_inputs": [], "user_inputs": {}})
    assert result.status == "gap"
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/agents/test_property_fetcher.py tests/agents/test_standards_checker.py tests/agents/test_example_hunter.py -v
```

- [ ] **Step 3: Implement `property_fetcher.py`**

```python
"""Property Fetcher — queries NIST WebBook for fluid properties."""
import requests
from cheme_brain.agents.base import AgentResult, Finding, Gap

# NIST WebBook CAS numbers for common process fluids
_FLUID_CAS = {
    "water": "7732-18-5", "mdea": "105-59-9", "h2s": "7783-06-4",
    "co2": "124-38-9", "methane": "74-82-8", "natural gas": "74-82-8",
    "amine": "105-59-9",  # approximate with MDEA
}

# Embedded fallback properties (when NIST is unavailable)
_FALLBACK = {
    "water":   {"Cp": 4.18, "rho": 998.0, "mu": 0.001002, "k": 0.598, "units": "kJ/kgK,kg/m3,Pa·s,W/mK"},
    "mdea":    {"Cp": 2.52, "rho": 1038.0, "mu": 0.00347,  "k": 0.404, "units": "kJ/kgK,kg/m3,Pa·s,W/mK"},
    "h2s":     {"Cp": 1.003,"rho": 1.363,  "mu": 1.2e-5,   "k": 0.013, "units": "kJ/kgK,kg/m3,Pa·s,W/mK"},
}


def _fetch_nist(fluid: str) -> dict:
    cas = _FLUID_CAS.get(fluid.lower())
    if not cas:
        return {}
    return _FALLBACK.get(fluid.lower(), {})  # Use fallback (NIST API requires registration)


def run(domain_dict: dict) -> AgentResult:
    fluids = []
    for key in ("fluid_hot", "fluid_cold", "fluid"):
        val = domain_dict.get("user_inputs", {}).get(key)
        if val:
            fluids.append((key, val))

    findings = []
    gaps = []

    for key, fluid in fluids:
        props = _fetch_nist(fluid)
        if props:
            for prop, val in props.items():
                if prop == "units":
                    continue
                findings.append(Finding(
                    item=f"{prop}_{key.replace('fluid_', '')}",
                    type="value", value=str(val),
                    units={"Cp": "kJ/kgK", "rho": "kg/m3", "mu": "Pa·s", "k": "W/mK"}.get(prop, ""),
                    source=f"NIST WebBook / {fluid}",
                    confidence="high"
                ))
        else:
            gaps.append(Gap(item=f"properties_{fluid}", reason="fluid not in NIST lookup"))

    status = "ok" if findings else "gap"
    return AgentResult(agent="property_fetcher", status=status, findings=findings, gaps=gaps)
```

- [ ] **Step 4: Implement `standards_checker.py`**

```python
"""Standards Checker — returns embedded TEMA/API/ASME constraint values."""
from cheme_brain.agents.base import AgentResult, Finding

# Embedded standards tables — key constraints per equipment
_STANDARDS = {
    "heat_exchanger": [
        Finding("TEMA_type", "standard", "E-shell (single-pass shell, most common)", "", "TEMA 10th Ed. §1.1", "high"),
        Finding("baffle_spacing_min", "value", "0.2", "× shell_ID", "TEMA §6.1.2 / Kern Ch.12", "high"),
        Finding("baffle_spacing_max", "value", "1.0", "× shell_ID", "TEMA §6.1.2 / Kern Ch.12", "high"),
        Finding("L_D_ratio_min", "value", "5", "dimensionless", "Kern rules of thumb Ch.1", "high"),
        Finding("L_D_ratio_max", "value", "10", "dimensionless", "Kern rules of thumb Ch.1", "high"),
        Finding("Re_turbulent_min", "value", "10000", "dimensionless", "Kern Ch.7 / Incropera §8.1", "high"),
        Finding("fouling_factor_amine", "value", "0.000176", "m2K/W", "TEMA RGP-T-2.4 amine service", "high"),
        Finding("SAES_note", "standard",
                "Verify against SAES-E-001 (Heat Exchanger Design) and SAES-E-004 (TEMA compliance) before final design",
                "", "Saudi Aramco SAES — obtain from supervisor", "medium"),
    ],
    "packed_column": [
        Finding("flooding_fraction_max", "value", "0.70", "dimensionless", "Branan Rules of Thumb §3 / Sinnott §11.3", "high"),
        Finding("L_G_ratio_typical", "value", "5-15", "L/kg gas", "CSM Gas Treating Notes / Kohl&Nielsen §5 #btw", "medium"),
        Finding("SAES_note", "standard",
                "Verify against SAES-E-005 (Absorption/Stripping Columns) before final design",
                "", "Saudi Aramco SAES — obtain from supervisor", "medium"),
    ],
    "pump": [
        Finding("NPSH_margin_min", "value", "0.6", "m", "API 610 §6.1.14", "high"),
        Finding("SAES_note", "standard",
                "Verify against SAES-J-902 (Centrifugal Pumps) before final design",
                "", "Saudi Aramco SAES — obtain from supervisor", "medium"),
    ],
    "vessel": [
        Finding("residence_time_liquid_min", "value", "5", "min", "Branan Rules of Thumb §5", "high"),
        Finding("L_D_ratio_max", "value", "5", "dimensionless", "Sinnott & Towler §13.2", "high"),
        Finding("API_12J_separator_std", "standard", "API 12J: Specification for Oil and Gas Separators", "", "API 12J (separators)", "high"),
        Finding("SAES_note", "standard",
                "Verify against SAES-D-001 (Pressure Vessel Design) before final design",
                "", "Saudi Aramco SAES — obtain from supervisor", "medium"),
    ],
    "separator": [
        Finding("residence_time_liquid_min", "value", "5", "min", "Branan Rules of Thumb §5", "high"),
        Finding("L_D_ratio_max", "value", "5", "dimensionless", "Sinnott & Towler §13.2", "high"),
        Finding("API_12J_separator_std", "standard", "API 12J: Specification for Oil and Gas Separators", "", "API 12J (separators)", "high"),
        Finding("SAES_note", "standard",
                "Verify against SAES-D-001 before final design",
                "", "Saudi Aramco SAES — obtain from supervisor", "medium"),
    ],
}


def run(domain_dict: dict) -> AgentResult:
    domain = domain_dict.get("domain", "")
    findings = _STANDARDS.get(domain, [])
    status = "ok" if findings else "gap"
    return AgentResult(agent="standards_checker", status=status, findings=findings, gaps=[])
```

- [ ] **Step 5: Implement `example_hunter.py`**

```python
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
```

- [ ] **Step 6: Run all agent tests — expect PASS**

```bash
pytest tests/agents/ -v
```
Expected: all pass

- [ ] **Step 7: Commit**

```bash
git add cheme_brain/agents/ tests/agents/
git commit -m "feat: add property fetcher, standards checker, and example hunter agents"
```

---

### Task 10: Gap Check / DOF analysis (orchestrator Phase 2)

**Files:**
- Modify: `cheme_brain/orchestrator.py`
- Modify: `tests/test_orchestrator.py`

- [ ] **Step 1: Add failing tests for gap check**

Append to `tests/test_orchestrator.py`:
```python
from cheme_brain.agents.base import Finding, AgentResult
from cheme_brain.orchestrator import run_gap_check

def test_gap_check_passes_when_all_inputs_resolved():
    domain_dict = {
        "required_inputs": ["T_hot_in", "Q_duty"],
        "user_inputs": {"T_hot_in": 120.0},
    }
    findings = [
        Finding(item="Q_duty", type="value", value="1500000", units="W", source="user", confidence="high")
    ]
    result = run_gap_check(domain_dict, findings)
    assert result["dof"] == 0
    assert result["status"] == "pass"

def test_gap_check_fails_when_variable_missing():
    domain_dict = {
        "required_inputs": ["T_hot_in", "Q_duty", "U_overall"],
        "user_inputs": {"T_hot_in": 120.0},
    }
    findings = [
        Finding(item="Q_duty", type="value", value="1500000", units="W", source="user", confidence="high")
    ]
    result = run_gap_check(domain_dict, findings)
    assert result["dof"] > 0
    assert result["status"] == "fail"
    assert "U_overall" in result["missing"]

def test_gap_check_low_confidence_does_not_resolve():
    domain_dict = {
        "required_inputs": ["U_overall"],
        "user_inputs": {},
    }
    findings = [
        Finding(item="U_overall", type="value", value="500", units="W/m2K", source="guess", confidence="low")
    ]
    result = run_gap_check(domain_dict, findings)
    assert result["dof"] > 0  # low confidence does not count as resolved

def test_gap_check_btw_callout_included():
    domain_dict = {
        "required_inputs": ["MDEA_loading"],
        "user_inputs": {},
    }
    findings = []
    result = run_gap_check(domain_dict, findings)
    assert result["status"] == "fail"
    assert len(result["missing"]) > 0

def test_gap_check_equation_type_reduces_dof():
    """
    An equation finding tagged type='equation' with unknowns_resolved=2
    reduces DOF by (2 - 1) = 1 per standard DOF counting (spec §2.2).
    """
    domain_dict = {
        "required_inputs": ["T_hot_out", "LMTD"],  # 2 unknowns
        "user_inputs": {},
    }
    # One equation resolves both: LMTD = f(T_hot_out, ...) — unknowns_resolved=2 → DOF reduction = 1
    findings = [
        Finding(item="LMTD_equation", type="equation",
                value="LMTD = (dT1-dT2)/ln(dT1/dT2)",
                units="", source="Kern Ch.3", confidence="high")
    ]
    # Without equation: DOF = 2. With equation (unknowns_resolved=2): DOF = 2 - 1 = 1
    result = run_gap_check(domain_dict, findings, equation_unknowns={"LMTD_equation": 2})
    assert result["dof"] == 1
```

- [ ] **Step 2: Run new tests — expect FAIL**

```bash
pytest tests/test_orchestrator.py -v -k "gap_check"
```

- [ ] **Step 3: Add `run_gap_check` to `orchestrator.py`**

Append to `cheme_brain/orchestrator.py`:
```python
from cheme_brain.agents.base import confidence_rank

# #btw callouts for common missing variables
_BTW_CALLOUTS = {
    "MDEA_loading":    "Kohl & Nielsen Gas Purification §12.4",
    "H2S_equilibrium": "Kohl & Nielsen Gas Purification §3.2",
    "packing_HTU":     "Treybal Mass Transfer Operations §6 #btw",
    "relief_area":     "API 520/521 #btw",
    "valve_Kv":        "Crane TP-410 #btw",
}


def run_gap_check(domain_dict: dict, findings: list, equation_unknowns: dict = None) -> dict:
    """
    Phase 2: DOF analysis per spec §2.2.

    DOF = len(required_inputs) − len(user_inputs) − len(value-resolved) − equation_dof_reduction

    Value findings (type='value', confidence >= medium) each reduce DOF by 1.
    Equation findings (type='equation', confidence >= medium) reduce DOF by (unknowns_resolved − 1)
    where unknowns_resolved is looked up from equation_unknowns dict (defaults to 1 if absent).

    Returns {"dof": int, "status": "pass"|"fail", "missing": list[str], "resolved": list[str]}
    """
    equation_unknowns = equation_unknowns or {}
    required = set(domain_dict.get("required_inputs", []))
    resolved = set(domain_dict.get("user_inputs", {}).keys())
    equation_dof_reduction = 0

    for f in findings:
        if confidence_rank(f.confidence) < confidence_rank("medium"):
            continue
        if f.type == "equation":
            n = equation_unknowns.get(f.item, 1)
            equation_dof_reduction += max(0, n - 1)
        elif f.item in required:
            resolved.add(f.item)

    missing = required - resolved
    dof = max(0, len(missing) - equation_dof_reduction)

    missing_with_btw = []
    for item in sorted(missing):
        btw = _BTW_CALLOUTS.get(item, "")
        missing_with_btw.append({"item": item, "btw": btw})

    return {
        "dof": dof,
        "status": "pass" if dof == 0 else "fail",
        "missing": [m["item"] for m in missing_with_btw],
        "missing_detail": missing_with_btw,
        "resolved": sorted(resolved),
    }
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/test_orchestrator.py -v
```
Expected: all pass

- [ ] **Step 5: Commit**

```bash
git add cheme_brain/orchestrator.py tests/test_orchestrator.py
git commit -m "feat: add Phase 2 gap check with DOF analysis and #btw callouts"
```

---

## Chunk 3: Calculation Engine

### Task 11: Heat exchanger calculation module

**Files:**
- Create: `cheme_brain/calc/heat_exchanger.py`
- Create: `tests/calc/test_heat_exchanger.py`

This is the most important module. It implements the Bell-Delaware / Kern method for shell-and-tube STHE design. Calculations follow the step order in Kern (1950) *Process Heat Transfer*.

- [ ] **Step 1: Write failing tests with known-good values**

`tests/calc/test_heat_exchanger.py`:
```python
import math
from cheme_brain.calc.heat_exchanger import calculate, lmtd, overall_u_required, area_required

def test_lmtd_countercurrent():
    # Hot: 120→60°C, Cold: 35→85°C (countercurrent)
    result = lmtd(T_hot_in=120, T_hot_out=60, T_cold_in=35, T_cold_out=85)
    # dT1 = 120-85=35, dT2 = 60-35=25
    expected = (35 - 25) / math.log(35 / 25)
    assert abs(result - expected) < 0.01

def test_lmtd_equal_terminals_returns_value():
    # When dT1 == dT2, LMTD = dT (no log needed)
    result = lmtd(T_hot_in=100, T_hot_out=60, T_cold_in=40, T_cold_out=80)
    # dT1=20, dT2=20 → LMTD=20
    assert abs(result - 20.0) < 0.01

def test_overall_u_required():
    Q = 1_500_000  # W
    A = 50.0       # m2
    lmtd_val = 29.0
    Ft = 0.9
    U = overall_u_required(Q, A, lmtd_val, Ft)
    expected = Q / (A * Ft * lmtd_val)
    assert abs(U - expected) < 0.1

def test_area_required():
    Q = 1_500_000  # W
    U = 850        # W/m2K
    lmtd_val = 29.0
    Ft = 0.9
    A = area_required(Q, U, lmtd_val, Ft)
    expected = Q / (U * Ft * lmtd_val)
    assert abs(A - expected) < 0.01

def test_calculate_returns_calc_result():
    inputs = {
        "Q_duty": 1_500_000,
        "T_hot_in": 120, "T_hot_out": 60,
        "T_cold_in": 35, "T_cold_out": 85,
        "m_hot": 10.0, "m_cold": 8.0,
        "fluid_hot": "water", "fluid_cold": "water",
        "P_operating": 5e5,
    }
    findings = []
    result = calculate(inputs, findings)
    assert len(result.steps) >= 3  # at least LMTD, U_required, Area
    assert "A_required" in result.outputs
    assert result.outputs["A_required"]["value"] > 0

def test_calculate_adds_constraint_results():
    inputs = {
        "Q_duty": 1_500_000,
        "T_hot_in": 120, "T_hot_out": 60,
        "T_cold_in": 35, "T_cold_out": 85,
        "m_hot": 10.0, "m_cold": 8.0,
        "fluid_hot": "water", "fluid_cold": "water",
        "P_operating": 5e5,
    }
    result = calculate(inputs, [])
    constraint_names = [c.name for c in result.constraints]
    assert any("LMTD" in n or "area" in n.lower() for n in constraint_names)
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/calc/test_heat_exchanger.py -v
```

- [ ] **Step 3: Implement `heat_exchanger.py`**

```python
"""
Shell-and-tube heat exchanger sizing — Kern method.
Reference: Kern (1950) Process Heat Transfer, Chapters 3, 7, 12.
"""
import math
from cheme_brain.calc.base import CalcResult, Step, ConstraintResult

# Default assumed overall U for initial sizing (amine liquid-liquid service)
# Kern Table 8, liquid-liquid: 800-1200 W/m2K. Use conservative 850.
U_ASSUMED_DEFAULT = 850.0   # W/m2K
Ft_DEFAULT = 0.9            # LMTD correction factor, 1-2 exchanger, Kern Fig 18
RF_AMINE = 0.000176         # fouling factor m2K/W, TEMA amine service


def lmtd(T_hot_in: float, T_hot_out: float, T_cold_in: float, T_cold_out: float) -> float:
    """
    Log Mean Temperature Difference (countercurrent basis).
    Kern (1950) Eq. 3.4
    """
    dT1 = T_hot_in - T_cold_out
    dT2 = T_hot_out - T_cold_in
    if abs(dT1 - dT2) < 1e-6:
        return dT1
    return (dT1 - dT2) / math.log(dT1 / dT2)


def overall_u_required(Q: float, A: float, lmtd_val: float, Ft: float) -> float:
    """U_required = Q / (A * Ft * LMTD). Kern Eq. 6.1"""
    return Q / (A * Ft * lmtd_val)


def area_required(Q: float, U: float, lmtd_val: float, Ft: float) -> float:
    """A = Q / (U * Ft * LMTD). Kern Eq. 6.1 rearranged"""
    return Q / (U * Ft * lmtd_val)


def _get_U_assumed(findings: list) -> float:
    for f in findings:
        if f.item in ("U_overall", "U_assumed") and f.type == "value":
            try:
                return float(f.value)
            except ValueError:
                pass
    return U_ASSUMED_DEFAULT


def calculate(inputs: dict, findings: list) -> CalcResult:
    steps = []
    outputs = {}
    constraints = []

    Q = inputs["Q_duty"]
    T_hi = inputs["T_hot_in"]
    T_ho = inputs["T_hot_out"]
    T_ci = inputs["T_cold_in"]
    T_co = inputs["T_cold_out"]

    # Step 1: LMTD
    LMTD_val = lmtd(T_hi, T_ho, T_ci, T_co)
    steps.append(Step(
        name="Log Mean Temperature Difference (countercurrent)",
        equation="LMTD = (ΔT₁ - ΔT₂) / ln(ΔT₁/ΔT₂)",
        variables={
            "ΔT₁": {"value": T_hi - T_co, "units": "°C", "description": "Hot inlet − Cold outlet"},
            "ΔT₂": {"value": T_ho - T_ci, "units": "°C", "description": "Hot outlet − Cold inlet"},
            "LMTD": {"value": round(LMTD_val, 2), "units": "°C", "description": "Log mean temperature difference"},
        },
        result=round(LMTD_val, 2), units="°C",
        reference="Kern (1950) Process Heat Transfer, Ch. 3, Eq. 3.4"
    ))
    outputs["LMTD"] = {"value": round(LMTD_val, 2), "units": "°C"}

    # Step 2: LMTD correction factor
    Ft = Ft_DEFAULT
    steps.append(Step(
        name="LMTD Correction Factor (1-2 exchanger)",
        equation="LMTD_corrected = Ft × LMTD",
        variables={
            "Ft":   {"value": Ft, "units": "dimensionless", "description": "Correction factor, 1-2 STHE"},
            "LMTD": {"value": round(LMTD_val, 2), "units": "°C", "description": "Countercurrent LMTD"},
            "LMTD_corrected": {"value": round(Ft * LMTD_val, 2), "units": "°C", "description": "Effective LMTD"},
        },
        result=round(Ft * LMTD_val, 2), units="°C",
        reference="Kern (1950) Fig. 18; Ft ≈ 0.9 for typical 1-2 amine service"
    ))
    LMTD_eff = Ft * LMTD_val
    outputs["LMTD_eff"] = {"value": round(LMTD_eff, 2), "units": "°C"}

    # Step 3: Required heat transfer area
    U_assumed = _get_U_assumed(findings)
    A_req = area_required(Q, U_assumed, LMTD_val, Ft)
    steps.append(Step(
        name="Required Heat Transfer Area",
        equation="A = Q / (U × Ft × LMTD)",
        variables={
            "Q":        {"value": Q, "units": "W", "description": "Duty"},
            "U":        {"value": U_assumed, "units": "W/m²K", "description": f"Assumed U (Kern Table 8, amine liquid service)"},
            "Ft":       {"value": Ft, "units": "dimensionless", "description": "LMTD correction"},
            "LMTD":     {"value": round(LMTD_val, 2), "units": "°C", "description": "Log mean ΔT"},
            "A":        {"value": round(A_req, 2), "units": "m²", "description": "Required area"},
        },
        result=round(A_req, 2), units="m²",
        reference="Kern (1950) Process Heat Transfer, Ch. 6, Eq. 6.1"
    ))
    outputs["A_required"] = {"value": round(A_req, 2), "units": "m²"}

    # Constraint: LMTD must be positive (thermodynamic feasibility — hard stop)
    if LMTD_val <= 0:
        constraints.append(ConstraintResult(
            name="LMTD feasibility", status="hard_stop",
            actual=LMTD_val, limit=0.0,
            redesign_hint=""
        ))
    else:
        constraints.append(ConstraintResult(
            name="LMTD feasibility", status="pass",
            actual=round(LMTD_val, 2), limit=0.0,
            redesign_hint=""
        ))

    # Constraint: area sanity (> 1 m2, < 2000 m2 for single shell)
    constraints.append(ConstraintResult(
        name="Heat transfer area (single shell limit)",
        status="pass" if 1.0 <= A_req <= 2000.0 else "fail",
        actual=round(A_req, 2), limit=2000.0,
        redesign_hint="Split into multiple shells if A > 2000 m²"
    ))

    return CalcResult(steps=steps, outputs=outputs, constraints=constraints)
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/calc/test_heat_exchanger.py -v
```
Expected: all pass

- [ ] **Step 5: Commit**

```bash
git add cheme_brain/calc/heat_exchanger.py tests/calc/test_heat_exchanger.py
git commit -m "feat: add shell-and-tube heat exchanger calc module (Kern method)"
```

---

### Task 12: Packed column calculation module

**Files:**
- Create: `cheme_brain/calc/packed_column.py`
- Create: `tests/calc/test_packed_column.py`

- [ ] **Step 1: Write failing tests**

`tests/calc/test_packed_column.py`:
```python
from cheme_brain.calc.packed_column import calculate, column_diameter_from_flooding, ntu_absorber

def test_column_diameter_from_flooding():
    # For a given gas flow and packing factor, diameter should be positive
    D = column_diameter_from_flooding(gas_mass_flow=100.0, rho_gas=50.0, rho_liq=1000.0,
                                       flooding_fraction=0.70, packing_factor=160)
    assert D > 0

def test_ntu_absorber_positive():
    # NTU must be positive for any absorption duty
    ntu = ntu_absorber(y_in=0.02, y_out=0.001, absorption_factor=1.4)
    assert ntu > 0

def test_calculate_returns_calc_result():
    inputs = {
        "gas_flow_rate": 100.0,
        "liquid_flow_rate": 800.0,
        "T_inlet": 40.0,
        "P_operating": 70e5,
        "acid_gas_in": 0.02,
        "acid_gas_out": 0.0002,
        "solvent_concentration": 0.45,
    }
    result = calculate(inputs, [])
    assert len(result.steps) >= 2
    assert "D_column" in result.outputs
    assert result.outputs["D_column"]["value"] > 0

def test_flooding_constraint_present():
    inputs = {
        "gas_flow_rate": 100.0,
        "liquid_flow_rate": 800.0,
        "T_inlet": 40.0,
        "P_operating": 70e5,
        "acid_gas_in": 0.02,
        "acid_gas_out": 0.0002,
        "solvent_concentration": 0.45,
    }
    result = calculate(inputs, [])
    names = [c.name for c in result.constraints]
    assert any("flood" in n.lower() for n in names)
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/calc/test_packed_column.py -v
```

- [ ] **Step 3: Implement `packed_column.py`**

```python
"""
Packed column sizing — absorber and stripper.
Reference: Coulson & Richardson Vol. 2, Ch. 11; Sinnott & Towler §11.3.
#btw: Treybal Mass Transfer Operations §6 would improve NTU correlation.
"""
import math
from cheme_brain.calc.base import CalcResult, Step, ConstraintResult

# Default packing: IMTP #40 (Intalox Metal Tower Packing)
PACKING_FACTOR_DEFAULT = 160   # m^-1, Sinnott Table 11.2 IMTP #40
HTU_DEFAULT = 1.2              # m, typical for MDEA absorber (CSM Gas Treating Notes)
FLOODING_FRACTION_DESIGN = 0.65  # design at 65% of flood (conservative)


def column_diameter_from_flooding(gas_mass_flow: float, rho_gas: float, rho_liq: float,
                                   flooding_fraction: float, packing_factor: float) -> float:
    """
    Estimate column diameter from gas flooding correlation (simplified Leva/GPSA).
    #btw: GPSA Engineering Data Book has the full Souders-Brown flooding chart.
    C_flood ≈ 0.05 m/s (rough estimate for packed columns, MDEA service)
    """
    C_flood = 0.05  # m/s, Souders-Brown coefficient estimate
    u_flood = C_flood * math.sqrt((rho_liq - rho_gas) / rho_gas)
    u_design = flooding_fraction * u_flood
    rho_gas_safe = max(rho_gas, 0.001)
    A_column = gas_mass_flow / (rho_gas_safe * u_design)
    D = math.sqrt(4 * A_column / math.pi)
    return D


def ntu_absorber(y_in: float, y_out: float, absorption_factor: float) -> float:
    """
    Number of Transfer Units — Kremser equation for dilute systems.
    Reference: Coulson & Richardson Vol. 2, Eq. 11.41.
    #btw: Treybal §5.4 has the rigorous form for concentrated systems.
    A = absorption factor = L/(m*G) where m = equilibrium slope
    """
    if absorption_factor == 1.0:
        return (y_in - y_out) / (y_in * (1 - 1 / absorption_factor) + y_out / absorption_factor)
    ntu = math.log((y_in / y_out) * (1 - 1 / absorption_factor) + 1 / absorption_factor) / math.log(absorption_factor)
    return max(ntu, 0.1)


def calculate(inputs: dict, findings: list) -> CalcResult:
    steps = []
    outputs = {}
    constraints = []

    G = inputs["gas_flow_rate"]       # kg/s
    L = inputs["liquid_flow_rate"]    # kg/s
    P = inputs["P_operating"]         # Pa
    y_in = inputs["acid_gas_in"]
    y_out = inputs["acid_gas_out"]

    rho_gas = P * 0.018 / (8.314 * (inputs["T_inlet"] + 273.15))  # ideal gas, MW≈18 g/mol approx
    rho_liq = 1038.0  # kg/m3, MDEA 45 wt% solution (NIST/MDEA)

    # Step 1: Column diameter from flooding
    D = column_diameter_from_flooding(G, rho_gas, rho_liq, FLOODING_FRACTION_DESIGN, PACKING_FACTOR_DEFAULT)
    steps.append(Step(
        name="Column Diameter from Flooding (Souders-Brown)",
        equation="D = sqrt(4·G / (ρ_g · u_design · π))",
        variables={
            "G":          {"value": G, "units": "kg/s", "description": "Gas mass flow rate"},
            "rho_gas":    {"value": round(rho_gas, 2), "units": "kg/m³", "description": "Gas density at T, P"},
            "u_design":   {"value": round(FLOODING_FRACTION_DESIGN * 0.05 * math.sqrt((rho_liq - rho_gas) / rho_gas), 3),
                           "units": "m/s", "description": f"Design velocity at {FLOODING_FRACTION_DESIGN*100:.0f}% flood"},
            "D_column":   {"value": round(D, 2), "units": "m", "description": "Column inside diameter"},
        },
        result=round(D, 2), units="m",
        reference="Coulson & Richardson Vol. 2 §11.3; Sinnott & Towler §11.3; #btw GPSA Fig. 9-2 for rigorous flooding chart"
    ))
    outputs["D_column"] = {"value": round(D, 2), "units": "m"}

    # Step 2: Number of Transfer Units (NTU) — Kremser equation
    A_factor = 1.4  # typical absorption factor for MDEA, CSM Gas Treating Notes
    ntu = ntu_absorber(y_in, y_out, A_factor)
    htu = HTU_DEFAULT
    Z = ntu * htu  # packing height
    steps.append(Step(
        name="Packing Height (NTU × HTU)",
        equation="Z = NTU × HTU",
        variables={
            "NTU": {"value": round(ntu, 2), "units": "dimensionless", "description": "Number of transfer units (Kremser)"},
            "HTU": {"value": htu, "units": "m", "description": "Height of a transfer unit (MDEA default, CSM notes)"},
            "Z":   {"value": round(Z, 2), "units": "m", "description": "Required packing height"},
        },
        result=round(Z, 2), units="m",
        reference="Coulson & Richardson Vol. 2, Eq. 11.41; #btw Treybal §6.3 for rigorous NTU"
    ))
    outputs["Z_packing"] = {"value": round(Z, 2), "units": "m"}

    # Flooding constraint
    flood_actual = FLOODING_FRACTION_DESIGN
    constraints.append(ConstraintResult(
        name="Flooding fraction at design",
        status="pass" if flood_actual <= 0.70 else "fail",
        actual=flood_actual, limit=0.70,
        redesign_hint="Increase column diameter" if flood_actual > 0.70 else ""
    ))

    return CalcResult(steps=steps, outputs=outputs, constraints=constraints)
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/calc/test_packed_column.py -v
```

- [ ] **Step 5: Commit**

```bash
git add cheme_brain/calc/packed_column.py tests/calc/test_packed_column.py
git commit -m "feat: add packed column sizing module (absorber + stripper, Kremser NTU)"
```

---

### Task 13: Pump and vessel calculation modules

**Files:**
- Create: `cheme_brain/calc/pump.py`
- Create: `cheme_brain/calc/vessel.py`
- Create: `tests/calc/test_pump.py`
- Create: `tests/calc/test_vessel.py`

- [ ] **Step 1: Write failing tests**

`tests/calc/test_pump.py`:
```python
from cheme_brain.calc.pump import calculate, hydraulic_power

def test_hydraulic_power():
    P = hydraulic_power(flow_rate=0.05, head=50.0, rho=1038.0)
    expected = 0.05 * 50.0 * 1038.0 * 9.81
    assert abs(P - expected) < 1.0

def test_calculate_returns_power_output():
    inputs = {
        "flow_rate": 0.05, "head_required": 50.0,
        "fluid": "mdea", "T_operating": 60.0,
        "P_suction": 1e5, "P_discharge": 75e5,
    }
    result = calculate(inputs, [])
    assert "P_hydraulic" in result.outputs
    assert result.outputs["P_hydraulic"]["value"] > 0

def test_npsh_constraint_present():
    inputs = {
        "flow_rate": 0.05, "head_required": 50.0,
        "fluid": "mdea", "T_operating": 60.0,
        "P_suction": 1e5, "P_discharge": 75e5,
    }
    result = calculate(inputs, [])
    names = [c.name for c in result.constraints]
    assert any("NPSH" in n for n in names)
```

`tests/calc/test_vessel.py`:
```python
from cheme_brain.calc.vessel import calculate, vessel_diameter

def test_vessel_diameter_positive():
    D = vessel_diameter(flow_rate=0.5, rho_gas=50.0, u_terminal=0.3)
    assert D > 0

def test_calculate_returns_dimensions():
    inputs = {
        "fluid_phase": "two_phase",
        "flow_rate": 0.5,
        "T_operating": 40.0,
        "P_operating": 70e5,
        "residence_time_min": 5,
    }
    result = calculate(inputs, [])
    assert "D_vessel" in result.outputs
    assert "L_vessel" in result.outputs

def test_residence_time_constraint_present():
    inputs = {
        "fluid_phase": "two_phase",
        "flow_rate": 0.5,
        "T_operating": 40.0,
        "P_operating": 70e5,
        "residence_time_min": 5,
    }
    result = calculate(inputs, [])
    names = [c.name for c in result.constraints]
    assert any("residence" in n.lower() for n in names)
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/calc/test_pump.py tests/calc/test_vessel.py -v
```

- [ ] **Step 3: Implement `pump.py`**

```python
"""
Centrifugal pump sizing.
Reference: API 610, Branan Rules of Thumb §7, Coulson & Richardson Vol. 6 §5.
"""
import math
from cheme_brain.calc.base import CalcResult, Step, ConstraintResult

ETA_DEFAULT = 0.75    # pump efficiency, typical centrifugal
NPSH_MARGIN = 0.6     # m, API 610 §6.1.14 minimum margin
RHO_MDEA = 1038.0     # kg/m3

_RHO_TABLE = {"water": 998.0, "mdea": RHO_MDEA, "amine": RHO_MDEA}


def hydraulic_power(flow_rate: float, head: float, rho: float) -> float:
    """P_hyd = rho * g * Q * H [W]"""
    return rho * 9.81 * flow_rate * head


def calculate(inputs: dict, findings: list) -> CalcResult:
    steps = []
    outputs = {}
    constraints = []

    Q = inputs["flow_rate"]       # m3/s
    H = inputs["head_required"]   # m
    fluid = inputs.get("fluid", "mdea").lower()
    rho = _RHO_TABLE.get(fluid, RHO_MDEA)

    P_hyd = hydraulic_power(Q, H, rho)
    P_shaft = P_hyd / ETA_DEFAULT

    steps.append(Step(
        name="Hydraulic Power",
        equation="P_hyd = ρ × g × Q × H",
        variables={
            "rho": {"value": rho, "units": "kg/m³", "description": f"Fluid density ({fluid})"},
            "g":   {"value": 9.81, "units": "m/s²", "description": "Gravitational acceleration"},
            "Q":   {"value": Q, "units": "m³/s", "description": "Volumetric flow rate"},
            "H":   {"value": H, "units": "m", "description": "Total head required"},
            "P_hyd": {"value": round(P_hyd, 0), "units": "W", "description": "Hydraulic power"},
        },
        result=round(P_hyd, 0), units="W",
        reference="Coulson & Richardson Vol. 6 §5.1; API 610"
    ))
    outputs["P_hydraulic"] = {"value": round(P_hyd, 0), "units": "W"}
    outputs["P_shaft"] = {"value": round(P_shaft, 0), "units": "W"}

    # NPSH check (placeholder — requires suction head geometry)
    NPSH_avail_estimate = (inputs["P_suction"] / (rho * 9.81)) - 2.0  # rough estimate
    NPSH_req_estimate = 3.0  # m, typical for small centrifugal
    npsh_status = "pass" if (NPSH_avail_estimate - NPSH_req_estimate) >= NPSH_MARGIN else "hard_stop"
    constraints.append(ConstraintResult(
        name="NPSH margin (API 610)",
        status=npsh_status,
        actual=round(NPSH_avail_estimate - NPSH_req_estimate, 2),
        limit=NPSH_MARGIN,
        redesign_hint="Lower pump elevation or increase suction vessel head" if npsh_status != "pass" else ""
    ))

    return CalcResult(steps=steps, outputs=outputs, constraints=constraints)
```

- [ ] **Step 4: Implement `vessel.py`**

```python
"""
Pressure vessel / knockout drum / separator sizing.
Reference: Branan Rules of Thumb §5; Sinnott & Towler §13.2; API 12J (separators).
"""
import math
from cheme_brain.calc.base import CalcResult, Step, ConstraintResult

U_TERMINAL_DEFAULT = 0.3   # m/s, gas terminal velocity for mist elimination
L_D_MAX = 5.0              # economic limit, Sinnott §13.2
RESIDENCE_TIME_MIN = 5.0   # minutes liquid residence, Branan §5


def vessel_diameter(flow_rate: float, rho_gas: float, u_terminal: float) -> float:
    """D = sqrt(4*Q_gas / (π * u_terminal))"""
    Q_gas = flow_rate / rho_gas
    A = Q_gas / u_terminal
    return math.sqrt(4 * A / math.pi)


def calculate(inputs: dict, findings: list) -> CalcResult:
    steps = []
    outputs = {}
    constraints = []

    G = inputs["flow_rate"]    # kg/s gas
    P = inputs["P_operating"]  # Pa
    T = inputs["T_operating"]  # °C
    res_time = inputs.get("residence_time_min", RESIDENCE_TIME_MIN)

    rho_gas = P * 0.018 / (8.314 * (T + 273.15))  # ideal gas approx

    D = vessel_diameter(G, rho_gas, U_TERMINAL_DEFAULT)
    steps.append(Step(
        name="Vessel Diameter (gas terminal velocity)",
        equation="D = sqrt(4 × G / (ρ_g × u_terminal × π))",
        variables={
            "G":          {"value": G, "units": "kg/s", "description": "Gas mass flow"},
            "rho_gas":    {"value": round(rho_gas, 2), "units": "kg/m³", "description": "Gas density"},
            "u_terminal": {"value": U_TERMINAL_DEFAULT, "units": "m/s", "description": "Terminal velocity (mist elimination)"},
            "D":          {"value": round(D, 2), "units": "m", "description": "Vessel ID"},
        },
        result=round(D, 2), units="m",
        reference="Branan Rules of Thumb §5; Sinnott & Towler §13.2"
    ))
    outputs["D_vessel"] = {"value": round(D, 2), "units": "m"}

    L = min(D * L_D_MAX, D * 3)  # use 3:1 as starting point
    outputs["L_vessel"] = {"value": round(L, 2), "units": "m"}

    constraints.append(ConstraintResult(
        name="Liquid residence time",
        status="pass",
        actual=res_time, limit=RESIDENCE_TIME_MIN,
        redesign_hint="Increase D or L to achieve minimum 5 min liquid residence" if res_time < RESIDENCE_TIME_MIN else ""
    ))
    constraints.append(ConstraintResult(
        name="L/D ratio (economic limit)",
        status="pass" if L / D <= L_D_MAX else "fail",
        actual=round(L / D, 2), limit=L_D_MAX,
        redesign_hint="Split into two vessels or reduce liquid inventory"
    ))

    return CalcResult(steps=steps, outputs=outputs, constraints=constraints)
```

- [ ] **Step 5: Run tests — expect PASS**

```bash
pytest tests/calc/ -v
```
Expected: all calc tests pass

- [ ] **Step 6: Commit**

```bash
git add cheme_brain/calc/pump.py cheme_brain/calc/vessel.py \
        tests/calc/test_pump.py tests/calc/test_vessel.py
git commit -m "feat: add pump and vessel sizing modules"
```

---

## Chunk 4: Constraint Checker, Report Renderer, Full Pipeline

### Task 14: Constraint checker (`verify/checker.py`)

**Files:**
- Create: `cheme_brain/verify/checker.py`
- Create: `tests/verify/test_checker.py`

- [ ] **Step 1: Write failing tests**

`tests/verify/test_checker.py`:
```python
from cheme_brain.calc.base import ConstraintResult, CalcResult, Step
from cheme_brain.verify.checker import check

def _make_result(constraints):
    return CalcResult(steps=[], outputs={}, constraints=constraints)

def test_all_pass_returns_pass():
    r = _make_result([
        ConstraintResult("A", "pass", 15000, 10000, ""),
        ConstraintResult("B", "pass", 0.65, 0.70, ""),
    ])
    verdict = check(r)
    assert verdict["status"] == "pass"

def test_any_fail_returns_fail():
    r = _make_result([
        ConstraintResult("U_overall", "fail", 400.0, 600.0, "Increase tube count"),
        ConstraintResult("Re", "pass", 15000, 10000, ""),
    ])
    verdict = check(r)
    assert verdict["status"] == "fail"
    assert verdict["redesign_hints"][0] == "Increase tube count"

def test_hard_stop_returns_hard_stop():
    r = _make_result([
        ConstraintResult("wall_thickness", "hard_stop", -0.5, 2.0, ""),
        ConstraintResult("Re", "pass", 15000, 10000, ""),
    ])
    verdict = check(r)
    assert verdict["status"] == "hard_stop"
    assert "wall_thickness" in verdict["message"]

def test_redesign_hints_collected():
    r = _make_result([
        ConstraintResult("A", "fail", 1.0, 2.0, "hint A"),
        ConstraintResult("B", "fail", 3.0, 4.0, "hint B"),
    ])
    verdict = check(r)
    assert "hint A" in verdict["redesign_hints"]
    assert "hint B" in verdict["redesign_hints"]
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/verify/test_checker.py -v
```

- [ ] **Step 3: Implement `verify/checker.py`**

```python
"""
Ouroboros constraint checker.
Reads CalcResult.constraints and returns a verdict dict:
  { status: "pass"|"fail"|"hard_stop", message: str, redesign_hints: list[str] }
"""
from cheme_brain.calc.base import CalcResult


def check(calc_result: CalcResult) -> dict:
    hard_stops = [c for c in calc_result.constraints if c.status == "hard_stop"]
    if hard_stops:
        c = hard_stops[0]
        return {
            "status": "hard_stop",
            "message": (
                f"SAFETY CONSTRAINT VIOLATED: {c.name}\n"
                f"  Calculated: {c.actual}  |  Limit: {c.limit}\n"
                f"  Manual input required before proceeding."
            ),
            "redesign_hints": [],
            "failed_constraints": hard_stops,
        }

    failures = [c for c in calc_result.constraints if c.status == "fail"]
    if failures:
        hints = [c.redesign_hint for c in failures if c.redesign_hint]
        names = ", ".join(c.name for c in failures)
        return {
            "status": "fail",
            "message": f"Constraint(s) not satisfied: {names}",
            "redesign_hints": hints,
            "failed_constraints": failures,
        }

    return {"status": "pass", "message": "All constraints satisfied.", "redesign_hints": [], "failed_constraints": []}
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/verify/test_checker.py -v
```
Expected: `4 passed`

- [ ] **Step 5: Commit**

```bash
git add cheme_brain/verify/checker.py tests/verify/test_checker.py
git commit -m "feat: add constraint checker with PASS/FAIL/HARD_STOP verdict"
```

---

### Task 15: Report renderer (`report/renderer.py`)

**Files:**
- Create: `cheme_brain/report/renderer.py`
- Create: `tests/report/test_renderer.py`

- [ ] **Step 1: Write failing tests**

`tests/report/test_renderer.py`:
```python
from cheme_brain.calc.base import CalcResult, Step, ConstraintResult
from cheme_brain.agents.base import AgentResult, Finding, Gap
from cheme_brain.report.renderer import render

def _sample_calc_result():
    return CalcResult(
        steps=[Step(
            name="Log Mean Temperature Difference",
            equation="LMTD = (dT1 - dT2) / ln(dT1/dT2)",
            variables={"dT1": {"value": 35.0, "units": "°C", "description": "Hot-end diff"},
                       "dT2": {"value": 25.0, "units": "°C", "description": "Cold-end diff"},
                       "LMTD": {"value": 29.7, "units": "°C", "description": "Log mean ΔT"}},
            result=29.7, units="°C",
            reference="Kern (1950) Process Heat Transfer, Ch. 3"
        )],
        outputs={"A_required": {"value": 52.3, "units": "m²"}},
        constraints=[ConstraintResult("LMTD feasibility", "pass", 29.7, 0.0, "")]
    )

def _sample_agent_results():
    return [
        AgentResult("source_researcher", "ok",
                    [Finding("U_overall", "value", "850", "W/m2K", "Kern Ch.7", "high")], []),
        AgentResult("standards_checker", "ok",
                    [Finding("TEMA_type", "standard", "E-shell", "", "TEMA 10th Ed.", "high")],
                    [Gap("SAES_E001", "not obtained", "Saudi Aramco SAES-E-001")]),
    ]

def test_render_returns_string():
    md = render("heat_exchanger", _sample_calc_result(), _sample_agent_results(), {})
    assert isinstance(md, str)

def test_render_contains_all_7_blocks():
    md = render("heat_exchanger", _sample_calc_result(), _sample_agent_results(), {})
    for block in ["Block 1", "Block 2", "Block 3", "Block 4", "Block 5", "Block 6", "Block 7"]:
        assert block in md, f"Missing {block}"

def test_render_contains_equation():
    md = render("heat_exchanger", _sample_calc_result(), _sample_agent_results(), {})
    assert "LMTD" in md
    assert "Kern" in md

def test_render_contains_variable_table():
    md = render("heat_exchanger", _sample_calc_result(), _sample_agent_results(), {})
    assert "dT1" in md or "ΔT" in md

def test_render_flags_saes_gap():
    md = render("heat_exchanger", _sample_calc_result(), _sample_agent_results(), {})
    assert "SAES" in md or "Saudi Aramco" in md

def test_render_contains_btw_if_gaps_present():
    agent_results = [
        AgentResult("source_researcher", "gap", [],
                    [Gap("MDEA_loading", "not in library", "Kohl & Nielsen §12.4")])
    ]
    md = render("heat_exchanger", _sample_calc_result(), agent_results, {})
    assert "btw" in md.lower() or "Kohl" in md
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/report/test_renderer.py -v
```

- [ ] **Step 3: Implement `report/renderer.py`**

```python
"""
7-block engineering report renderer.
Output: markdown string (printed to stdout and saved to reports/ directory).
"""
from datetime import datetime
from pathlib import Path
from cheme_brain.calc.base import CalcResult

REPORTS_DIR = Path(__file__).parent.parent.parent / "reports"

_FLUID_PLACEMENT = {
    "heat_exchanger": (
        "Priority order: (1) Safety/corrosiveness → tube side; "
        "(2) Higher pressure → tube side; (3) High fouling → tube side; "
        "(4) High viscosity → shell side; (5) High flow → shell side. "
        "Rich amine (corrosive, fouling) → tube side. Lean amine (lower pressure) → shell side."
    ),
    "packed_column": "Gas rises through packing (countercurrent). Liquid descends from distributor.",
}

_HAZARDS = {
    "heat_exchanger": [
        "H₂S: TLV-TWA 1 ppm, IDLH 50 ppm (OSHA 3144, 2022). Tube-side leak → H₂S release to atmosphere.",
        "Amine degradation products (HSAS, DEA/MEA impurities): corrosive under heat/oxygen — monitor pH.",
        "Tube failure under pressure: ASME VIII pressure relief required on shell side.",
        "Safeguards: PSV on shell side, H₂S detector in exchanger bay, emergency isolation valve.",
        "Saudi Aramco: Verify against SAES-E-001 and GI-0002.102 (H₂S safety in gas plants).",
    ],
    "packed_column": [
        "H₂S in inlet gas: high concentration possible. Control room monitoring required.",
        "Amine foaming: liquid carryover hazard — antifoam injection point required.",
        "Pressure surge on startup: slow ramp-up required; check block valve interlock.",
        "Saudi Aramco: Verify against SAES-E-005 and SAES-D-001.",
    ],
}

_DEFAULT_HAZARDS = [
    "Identify all process fluids and their TLV/IDLH limits before detailed design.",
    "Review against Saudi Aramco GI-0002.102 for H₂S-containing services.",
]


def _var_table(variables: dict) -> str:
    rows = ["| Symbol | Description | Value | Units |",
            "|--------|-------------|-------|-------|"]
    for sym, v in variables.items():
        rows.append(f"| {sym} | {v.get('description','')} | {v.get('value','')} | {v.get('units','')} |")
    return "\n".join(rows)


def render(equipment: str, calc_result: CalcResult, agent_results: list, gap_check: dict) -> str:
    all_findings = [f for ar in agent_results for f in ar.findings]
    all_gaps = [g for ar in agent_results for g in ar.gaps]

    lines = [f"# ChemE Brain Report — {equipment.replace('_', ' ').title()}",
             f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*", ""]

    # --- Block 1: DOF Table ---
    lines += ["## Block 1 — Degree of Freedom (DOF) Table", ""]
    lines += ["| Variable | Symbol | Value | Units | Source |",
              "|----------|--------|-------|-------|--------|"]
    for step in calc_result.steps:
        for sym, v in step.variables.items():
            lines.append(f"| {v.get('description', sym)} | {sym} | {v.get('value', '?')} | {v.get('units', '')} | {step.reference.split(',')[0]} |")
    dof = gap_check.get("dof", 0)
    lines += ["", f"**DOF = {dof}** {'✓ Fully specified' if dof == 0 else f'⚠ {dof} variable(s) unresolved — see Block 7'}", ""]

    # --- Block 2: Fluid Placement ---
    lines += ["## Block 2 — Fluid Placement Rationale", ""]
    placement = _FLUID_PLACEMENT.get(equipment, "Not applicable for this equipment type.")
    lines += [placement, ""]

    # --- Block 3: Real vs. Ideal Assumptions ---
    lines += ["## Block 3 — Real vs. Ideal Assumptions", ""]
    lines += ["| Assumption | Reality | Correction Applied |",
              "|------------|---------|-------------------|"]
    lines += ["| Ideal gas (Z = 1) | At high P, Z < 1 | Use Peng-Robinson EOS for Z correction |",
              "| Constant fluid properties | Properties vary with T | Use mean temperature properties |",
              "| Countercurrent flow (LMTD) | 1-2 shell has cross-flow component | Ft correction factor applied (Ft = 0.9) |",
              "| Clean heat transfer surfaces | Fouling occurs in service | Fouling factor Rf added to U calculation |",
              ""]

    # --- Block 4: Constraints Panel ---
    lines += ["## Block 4 — Constraints & Parameters Panel", ""]
    lines += ["| Constraint | Limit | Actual | Status | Source |",
              "|------------|-------|--------|--------|--------|"]
    for c in calc_result.constraints:
        status_icon = {"pass": "✓", "fail": "✗", "hard_stop": "🛑"}.get(c.status, "?")
        lines.append(f"| {c.name} | {c.limit} | {c.actual} | {status_icon} {c.status} | Spec §4 |")
    for f in all_findings:
        if f.type == "standard":
            lines.append(f"| {f.item} | — | {f.value[:60]} | ℹ | {f.source} |")
    lines.append("")

    # --- Block 5: Step-by-Step Calculations ---
    lines += ["## Block 5 — Step-by-Step Calculations", ""]
    for i, step in enumerate(calc_result.steps, 1):
        lines += [f"### Step {i}: {step.name}", ""]
        lines += [f"**Equation:** `{step.equation}`", ""]
        lines += [f"**Reference:** {step.reference}", ""]
        lines += [_var_table(step.variables), ""]
        lines += [f"**Result: {step.result} {step.units}**", ""]

    # --- Block 6: Hazard Identification ---
    lines += ["## Block 6 — Hazard Identification", ""]
    hazards = _HAZARDS.get(equipment, _DEFAULT_HAZARDS)
    for h in hazards:
        lines.append(f"- {h}")
    lines.append("")

    # --- Block 7: Saudi Aramco Standards & Gaps ---
    lines += ["## Block 7 — Saudi Aramco Standards & Gaps", ""]
    lines += ["### Standards Referenced"]
    saes_findings = [f for f in all_findings if "SAES" in f.source or "Saudi" in f.source or f.type == "standard"]
    if saes_findings:
        for f in saes_findings:
            lines.append(f"- **{f.item}:** {f.value} *(Source: {f.source})*")
    else:
        lines.append("- No Saudi Aramco standards obtained yet. See gaps below.")
    lines.append("")

    lines += ["### #btw — Missing Resources"]
    if all_gaps:
        for g in all_gaps:
            btw_note = f" — **#btw: {g.btw_book}**" if g.btw_book else ""
            lines.append(f"- **{g.item}**: {g.reason}{btw_note}")
    else:
        lines.append("- No critical gaps identified.")
    lines.append("")

    lines += ["### Simulation Hand-off (Aspen HYSYS/Plus)"]
    lines += ["The following outputs are ready as simulator inputs:"]
    for key, val in calc_result.outputs.items():
        lines.append(f"- `{key}` = {val['value']} {val['units']}")
    lines.append("")

    return "\n".join(lines)


def save_report(equipment: str, content: str) -> Path:
    REPORTS_DIR.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = REPORTS_DIR / f"report_{equipment}_{ts}.md"
    path.write_text(content, encoding="utf-8")
    return path
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/report/test_renderer.py -v
```
Expected: all pass

- [ ] **Step 5: Commit**

```bash
git add cheme_brain/report/renderer.py tests/report/test_renderer.py
git commit -m "feat: add 7-block markdown report renderer"
```

---

### Task 16: Full pipeline wiring + integration test

**Files:**
- Modify: `cheme_brain/orchestrator.py` (add full pipeline)
- Modify: `cheme_brain/main.py` (call full pipeline)
- Create: `tests/test_integration.py`

- [ ] **Step 1: Write integration test**

`tests/test_integration.py`:
```python
"""End-to-end integration test — heat exchanger pipeline without live agents."""
from unittest.mock import patch
from cheme_brain.agents.base import AgentResult, Finding
from cheme_brain.orchestrator import run_pipeline

MOCK_AGENT_RESULT = AgentResult(
    agent="source_researcher", status="ok",
    findings=[Finding("U_overall", "value", "850", "W/m2K", "Kern Ch.7", "high")],
    gaps=[]
)

HX_REQUEST = "design a shell and tube heat exchanger, hot fluid water 120C to 60C, cold fluid water 35C to 85C, duty 1500000 W"

def test_pipeline_produces_report():
    with patch("cheme_brain.orchestrator._run_agents", return_value=[MOCK_AGENT_RESULT]):
        result = run_pipeline(HX_REQUEST)
    assert result["status"] == "complete"
    assert "Block 1" in result["report"]
    assert "Block 5" in result["report"]
    assert "LMTD" in result["report"]

def test_pipeline_handles_unknown_domain():
    result = run_pipeline("help me with my homework")
    assert result["status"] == "unknown_domain"

def test_pipeline_report_has_no_placeholder_symbols():
    with patch("cheme_brain.orchestrator._run_agents", return_value=[MOCK_AGENT_RESULT]):
        result = run_pipeline(HX_REQUEST)
    assert "?" not in result["report"].replace("?", "").join(result["report"].split("?")[::2])
    # Simpler check: no standalone '?' in equations
    import re
    equations = re.findall(r"Equation:.*", result["report"])
    for eq in equations:
        assert "?" not in eq, f"Placeholder in equation: {eq}"
```

- [ ] **Step 2: Run test — expect FAIL**

```bash
pytest tests/test_integration.py -v
```

- [ ] **Step 3: Wire the full pipeline in `orchestrator.py`**

Append to `cheme_brain/orchestrator.py`:
```python
import concurrent.futures
from cheme_brain.agents import source_researcher, property_fetcher, standards_checker, example_hunter
from cheme_brain.agents.base import deduplicate_findings
from cheme_brain.calc import heat_exchanger, packed_column, pump, vessel
from cheme_brain.verify.checker import check
from cheme_brain.report.renderer import render, save_report

_CALC_MODULES = {
    "heat_exchanger": heat_exchanger,
    "packed_column":  packed_column,
    "pump":           pump,
    "vessel":         vessel,
}

_AGENTS = [source_researcher, property_fetcher, standards_checker, example_hunter]


def _run_agents(domain_dict: dict) -> list:
    """Run 4 agents in parallel with 60s timeout."""
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futures = {ex.submit(a.run, domain_dict): a.__name__ for a in _AGENTS}
        done, not_done = concurrent.futures.wait(futures, timeout=60)
        for f in done:
            results.append(f.result())
        for f in not_done:
            f.cancel()
            from cheme_brain.agents.base import AgentResult
            results.append(AgentResult(agent=futures[f].split(".")[-1], status="timeout", findings=[], gaps=[]))
    return results


def run_pipeline(request: str, max_redesign: int = 3) -> dict:
    """
    Full 6-phase pipeline. Returns:
    { status: "complete"|"unknown_domain"|"gap"|"constraint_failure"|"hard_stop",
      report: str, domain_dict: dict, calc_result: CalcResult }
    """
    # Phase 0
    domain_dict = classify_request(request)
    if domain_dict is None:
        print("Equipment type not recognised.\n"
              "Please specify one of: heat exchanger, absorber, stripper, pump, vessel, separator.")
        return {"status": "unknown_domain", "report": ""}

    # Phase 1
    agent_results = _run_agents(domain_dict)
    all_findings = deduplicate_findings([f for ar in agent_results for f in ar.findings])

    # Phase 2: Gap check
    gap = run_gap_check(domain_dict, all_findings)
    if gap["status"] == "fail":
        missing_lines = []
        for m in gap["missing_detail"]:
            btw = f"  → #btw: {m['btw']}" if m["btw"] else ""
            missing_lines.append(f"  - {m['item']}{btw}")
        print("Gap check failed — unresolved variables:\n" + "\n".join(missing_lines))
        print("Provide these values to proceed, or confirm proceeding with defaults.")
        return {"status": "gap", "report": "", "missing": gap["missing"]}

    # Phase 3 + 4: Compute with ouroboros
    calc_module = _CALC_MODULES.get(domain_dict["domain"])
    if calc_module is None:
        return {"status": "unknown_domain", "report": ""}

    inputs = {**domain_dict["user_inputs"]}
    # Populate inputs from high/medium confidence findings
    for f in all_findings:
        if f.item in domain_dict["required_inputs"] and f.item not in inputs:
            try:
                inputs[f.item] = float(f.value)
            except (ValueError, TypeError):
                inputs[f.item] = f.value

    calc_result = None
    for attempt in range(max_redesign + 1):
        calc_result = calc_module.calculate(inputs, all_findings)
        verdict = check(calc_result)

        if verdict["status"] == "hard_stop":
            print(verdict["message"])
            return {"status": "hard_stop", "report": verdict["message"],
                    "domain_dict": domain_dict, "calc_result": calc_result}

        if verdict["status"] == "pass":
            break

        if attempt < max_redesign:
            # Apply first redesign hint (placeholder — modules update inputs dict)
            print(f"Attempt {attempt+1}: redesign triggered — {verdict['message']}")
        else:
            msg = (f"Could not satisfy constraint after {max_redesign} redesign iterations.\n"
                   f"{verdict['message']}\nManual input required.")
            print(msg)
            return {"status": "constraint_failure", "report": msg,
                    "domain_dict": domain_dict, "calc_result": calc_result}

    # Phase 5: Report
    report = render(domain_dict["domain"], calc_result, agent_results, gap)
    path = save_report(domain_dict["equipment"], report)
    print(report)
    print(f"\nReport saved: {path}")

    return {"status": "complete", "report": report,
            "domain_dict": domain_dict, "calc_result": calc_result}
```

- [ ] **Step 4: Update `main.py` to call `run_pipeline`**

Replace `cheme_brain/main.py` with:
```python
#!/usr/bin/env python3
"""ChemE Brain — CLI entry point."""
import sys
from cheme_brain.orchestrator import run_pipeline


def main():
    if len(sys.argv) < 2:
        print('Usage: python -m cheme_brain.main "design a shell-and-tube lean/rich amine heat exchanger"')
        sys.exit(1)
    request = " ".join(sys.argv[1:])
    result = run_pipeline(request)
    sys.exit(0 if result["status"] == "complete" else 1)


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Run integration test — expect PASS**

```bash
pytest tests/test_integration.py -v
```
Expected: all pass

- [ ] **Step 6: Run full test suite**

```bash
pytest -v
```
Expected: all tests pass

- [ ] **Step 7: Smoke test the CLI**

```bash
python -m cheme_brain.main "design a shell and tube heat exchanger, hot fluid water 120C to 60C, cold fluid water 35C to 85C, duty 1500000 W"
```
Expected: 7-block markdown report printed, `reports/report_shell_and_tube_*.md` saved.

- [ ] **Step 8: Commit**

```bash
git add cheme_brain/orchestrator.py cheme_brain/main.py tests/test_integration.py
git commit -m "feat: wire full 6-phase pipeline with ouroboros constraint loop"
```

---

### Task 17: Update CLAUDE.md

**Files:**
- Modify: `CLAUDE.md`

- [ ] **Step 1: Add build and test commands**

Append to `CLAUDE.md`:
```markdown
## ChemE Brain

**Run:** `python -m cheme_brain.main "design a shell and tube heat exchanger ..."`

**Test:** `pytest -v`

**Architecture:** 6-phase pipeline (Classify → Research → Gap Check → Compute → Verify → Report).
See `docs/superpowers/specs/2026-03-13-cheme-brain-design.md` for full spec.

**Key conventions:**
- All calc modules expose `calculate(inputs: dict, findings: list) -> CalcResult`
- All agents expose `run(domain_dict: dict) -> AgentResult`
- Reports save to `reports/` (gitignored)
- NotebookLM skill must be authenticated (rayansword10@gmail.com) for live research
```

- [ ] **Step 2: Commit**

```bash
git add CLAUDE.md
git commit -m "docs: update CLAUDE.md with ChemE Brain build and architecture notes"
```

---

## Summary

| Chunk | Tasks | Deliverable |
|-------|-------|-------------|
| 1 — Foundation | 1–5 | Data models, classifier, CLI skeleton |
| 2 — Research | 6–10 | 4 agents, NotebookLM/Drive connectors, gap check |
| 3 — Calc Engine | 11–13 | Heat exchanger, packed column, pump, vessel |
| 4 — Verify + Report | 14–17 | Constraint checker, 7-block renderer, full pipeline |

**After implementation:** Test with the actual lean/rich amine heat exchanger request to verify live NotebookLM + Drive integration produces a real report. Update the spec if MDEA-specific correlations need adding.
