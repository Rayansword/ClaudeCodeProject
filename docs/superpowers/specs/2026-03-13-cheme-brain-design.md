# ChemE Brain — Design Specification

**Date:** 2026-03-13
**Project:** Gas Sweetening Senior Design (ChE 499) — MDEA, 100 MMSCFD
**Author:** Rayan Bakhsh + Claude Code

---

## 1. Purpose

ChemE Brain is a professional chemical engineering assistant that transforms a natural-language request (e.g., "design a shell-and-tube heat exchanger for rich amine cooling") into a complete, auditable engineering deliverable: step-by-step calculations with equations, unit-consistent variable tables, assumption statements, degree-of-freedom analysis, hazard identification, Saudi Aramco standards compliance notes, and an explicit list of unresolved gaps for simulation hand-off.

The system is designed for KAU ChE 499 senior design work, built around a 100 MMSCFD MDEA gas-sweetening plant.

---

## 2. Architecture

### 2.1 Six-Phase Pipeline

```
Phase 0 — Classify  → Keyword match → domain dict; unknown domain → ask user
Phase 1 — Research  → 4 sub-agents dispatch in parallel (see §2.2); aggregate results
Phase 2 — Gap Check → DOF analysis: all required variables resolved?
                       PASS (DOF=0) → Phase 3; FAIL → halt + list missing variables
Phase 3 — Compute   → Step-by-step calculation using resolved inputs + findings
Phase 4 — Verify    → Constraint check → redesign loop if needed
Phase 5 — Report    → 7-block engineering deliverable (see §3)
```

**Phase 0 — Domain Classification:**
A keyword matcher checks the request against a fixed domain table. Output is a typed dict passed to all subsequent phases:
```python
{
  "domain": "heat_exchanger",           # heat_exchanger | packed_column | pump | vessel | separator
  "equipment": "shell_and_tube",        # sub-type from domain vocabulary
  "required_inputs": ["Q_duty", "T_hot_in", "T_hot_out", "m_hot", ...],   # full list per equipment module
  "user_inputs": {"T_hot_in": 120, "T_hot_out": 60, ...}                  # extracted from user message
}
```
Unknown domain → print "Equipment type not recognised. Please specify one of: heat exchanger, absorber, stripper, pump, vessel, separator." and halt.

**Phase 1 — Research (single phase, 4 parallel agents):**
All four agents receive the Phase 0 domain dict and run concurrently. Their outputs are merged into a single `findings` list (list of finding dicts from the standard envelope). Duplicate findings (same `item` key) are deduplicated; higher-confidence result retained. Total elapsed time for Phase 1 ≤ 60 seconds; agents that have not returned by then are marked `status: timeout`.

**Phase 2 — Gap Check (DOF analysis):**
DOF = len(required_inputs) − len(user_inputs) − len(resolved_from_findings).
- A required input is "resolved" if a finding with matching item key and `confidence` ≥ "medium" exists.
- An "independent equation" is a finding item that is an equation (tagged `type: equation`), which reduces DOF by (number of unknowns it resolves − 1) per standard DOF counting.
- If DOF = 0 → proceed to Phase 3. If DOF > 0 → halt, print table of unresolved variables + any #btw callouts, require user to provide missing values or confirm proceeding with estimates.

### 2.2 Four Parallel Sub-Agents

| Agent | Sources | Responsibility |
|---|---|---|
| **Source Researcher** | NotebookLM (Tier 1) → Drive MCP (Tier 2) | Correlations, design equations, physical properties, literature precedent |
| **Property Fetcher** | NIST WebBook, PubChem, DIPPR look-up | Fluid physical properties: Cp, μ, ρ, k, Pr at operating conditions |
| **Standards Checker** | TEMA, API 660/661, ASME VIII, OSHA, IEC 61511 | Code compliance; Saudi Aramco SAES equivalents flagged |
| **Example Hunter** | GitHub (Kitchin, Kantor, APMonitor repos) | Worked solved examples confirming approach |

**Sub-agent output schema (all agents return the same envelope):**
```python
{
  "agent": str,           # "source_researcher" | "property_fetcher" | "standards_checker" | "example_hunter"
  "status": str,          # "ok" | "gap" | "error" | "timeout"
  "findings": [
    {
      "item": str,        # variable name or equation name being resolved (must match required_inputs key or be tagged type:equation)
      "type": str,        # "value" | "equation" | "standard" | "example"
      "value": str,       # numeric string or equation text
      "units": str,       # SI or process units; empty string if equation
      "source": str,      # "Kern Ch.3", "NIST/H2O", etc.
      "confidence": str   # "high" | "medium" | "low"
    }
  ],
  "gaps": [
    {
      "item": str,        # variable name that could not be resolved
      "reason": str,      # "not found in library" | "requires subscription" | etc.
      "btw_book": str     # suggested book title and chapter, or empty string
    }
  ]
  # Note: no raw_text field — agents parse their output before returning
}
```
Phase 2 Gap Check aggregates all four findings lists. Deduplication: if two agents return a finding for the same `item`, retain the one with higher `confidence` (high > medium > low).

**Module layout for `cheme_brain/agents/`:**
```
agents/
  source_researcher.py   # calls notebooklm_connector + drive_connector; returns envelope
  property_fetcher.py    # calls NIST/PubChem via web; returns envelope
  standards_checker.py   # looks up TEMA/API tables embedded in module; returns envelope
  example_hunter.py      # searches GitHub repos via web; returns envelope
  notebooklm_connector.py  # low-level: shell-calls the notebooklm skill; returns raw text
  drive_connector.py       # low-level: calls mcp__google-drive__search; returns raw text
```

**NotebookLM Connector — implementation contract:**
- `notebooklm_connector.ask(question: str, notebook_id: str) -> str`
- Implementation: `subprocess.run(["python", "scripts/run.py", "ask_question.py", "--question", question, "--notebook-id", notebook_id], cwd="C:/Users/MSI/.claude/skills/notebooklm/", capture_output=True, text=True, env={**os.environ, "PYTHONUTF8": "1"})`
- `run.py` internally `exec`s `ask_question.py` in the skill's virtual environment — this is the existing skill's standard invocation pattern.
- Return: `proc.stdout` (full output text). If `proc.returncode != 0` or the string "Could not find query input" or "Access Request" appears in stdout, raise `NotebookLMError(proc.stdout)`.
- Caller (`source_researcher.py`) catches `NotebookLMError`, logs the failure, and falls back to `drive_connector.search(question)`.
- Auth: single saved state (rayansword10@gmail.com active); 6d0310c7 notebook requires re-auth (documented in reference_notebooklm.md).

**Drive Connector — implementation contract:**
- `drive_connector.search(query: str, folder_id: str = None) -> str`
- Implementation: calls `mcp__google-drive__search(query=query)` (full-text search across Drive); if `folder_id` specified, post-filters results to that folder. Follow-up call to `mcp__google-drive__getGoogleDocContent` or `mcp__google-drive__downloadFile(exportMimeType="text/plain")` to retrieve text of top 3 matching documents.
- Return: concatenated text of top 3 results, truncated to 8000 characters total.
- Default folder IDs searched: textbooks folder `1IH-qm26Nr438x-_ZpokHeqLnumeKsmC9`, then senior design folder `1_Pie7ARfICNH2Y_o3G17XesMKn8RZT7M`.

### 2.3 Resource Tiers

| Tier | Source | Access |
|---|---|---|
| 1 | NotebookLM notebooks (057b7e3f — rayansword10; 6d0310c7 — rayanbakhsh03) | patchright browser automation |
| 2 | Drive MCP — folder 1IH-qm26Nr438x-_ZpokHeqLnumeKsmC9 (ChE textbooks) | `mcp__google-drive__*` tools |
| 2 | Drive MCP — folder 1_Pie7ARfICNH2Y_o3G17XesMKn8RZT7M (Senior design) | `mcp__google-drive__*` tools |
| 3 | #btw callout — book not in library | Explicit gap logged; user notified |

**Critical missing books (Tier 3 callouts):**
- Kohl & Nielsen — *Gas Purification* (most critical; CSM notes partially substitute)
- GPSA Engineering Data Book (process data, phase diagrams)
- Crane TP-410 (valve/fitting pressure drop)
- API 520/521 (relief valve sizing)
- Treybal — *Mass Transfer Operations* (absorption column theory)
- Fontana — *Corrosion Engineering*
- Seborg — *Process Dynamics and Control*

---

## 3. Report Format (7 Blocks)

Every engineering answer produces all seven blocks, scaled to the task complexity.

### Block 1 — Degree of Freedom (DOF) Table
Lists all variables, their known/unknown status, and counts. System is specified when DOF = 0.

```
| Variable | Symbol | Value | Units | Source |
|----------|--------|-------|-------|--------|
| Tube OD  | d_o    | ?     | mm    | unknown |
...
DOF = unknowns − independent equations = [n]
```

### Block 2 — Fluid Placement Rationale
States which fluid goes shell-side vs. tube-side and why. When criteria conflict, the following priority order applies (higher priority wins):

1. **Safety / corrosiveness** — corrosive or toxic fluid always goes tube-side (containment, re-tubing access) — *overrides all other criteria*
2. **Pressure** — higher-pressure fluid tube-side (smaller volume to pressure-rate = cheaper)
3. **Fouling** — high-fouling fluid tube-side (mechanical cleaning access)
4. **Viscosity** — high-viscosity fluid shell-side (better shell-side turbulence promotion)
5. **Flow rate** — higher volumetric flow shell-side (lower ΔP for same cross section)

If criteria 2–5 conflict and no single criterion dominates, the rationale states the conflict explicitly and recommends tube-side as the conservative default.

### Block 3 — Real vs. Ideal Assumptions
Explicit list of every simplifying assumption and the real correction applied.

```
Assumption: Ideal gas behaviour (Z = 1)
Reality: At 70 bar, compressibility factor Z = 0.89 (from NIST/Peng-Robinson)
Correction applied: P·V = Z·n·R·T
```

### Block 4 — Constraints & Parameters Panel
Tabular listing of all operating and design constraints:
- Process window (T_min/T_max, P_min/P_max, ΔP_max)
- Flow regime requirement (Re, turbulent criterion Re > 10,000)
- Heat transfer adequacy (U_calculated ≥ U_required, fouling factor RF)
- Mechanical limits (tube wall thickness ASME minimum, TEMA type)
- Rules of thumb (baffle spacing = 0.2–1.0 × shell ID; L/D = 5–10)

### Block 5 — Step-by-Step Calculation
Each calculation step shows:
1. Equation name and source reference
2. Equation in symbolic form
3. Variable table with values and units
4. Numeric substitution
5. Result with units

**Example format:**
```
Step 3: Log Mean Temperature Difference

Equation: LMTD = (ΔT₁ - ΔT₂) / ln(ΔT₁/ΔT₂)
Reference: Kern (1950) Process Heat Transfer, Ch. 3

| Variable | Description        | Value  | Units |
|----------|--------------------|--------|-------|
| ΔT₁      | Hot-end temp diff  | 42.5   | °C    |
| ΔT₂      | Cold-end temp diff | 18.3   | °C    |
| LMTD     | Log mean ΔT        | 28.7   | °C    |

Result: LMTD = (42.5 − 18.3) / ln(42.5/18.3) = 28.7 °C
```

### Block 6 — Hazard Identification
For every process stream or operation, lists:
- Hazardous properties (H₂S TLV-TWA 1 ppm; amine degradation products)
- OSHA/regulatory limits
- Failure modes and consequences
- Required safeguards (instrumented protective functions, IPFs)
- Reference to Saudi Aramco General Instructions (GI) or SAES equivalent

### Block 7 — Saudi Aramco Standards & Gaps
- SAES/SAEP/GI/SAMSS references cited by topic
- Where exact SAES text is unavailable: international equivalent stated (TEMA, API, ASME) with note: *"Verify against SAES-[code] before final design"*
- Explicit list of unresolved gaps and what is needed for simulation hand-off (Aspen HYSYS/Plus)

---

## 4. Verification Loop (Ouroboros)

After Phase 4 (Compute), Phase 5 checks all constraints from Block 4 against calculated outputs.

```
PASS       → proceed to Phase 5 (Report)
FAIL       → constraint failure: apply redesign hint from constraint table
             → re-run Phase 3 (Compute) with adjusted parameters
             → maximum 3 redesign iterations; if still FAIL after 3 attempts:
               print "Could not satisfy constraint [name] after 3 redesign iterations.
               Last calculated value: [actual] vs. limit [limit].
               Manual input required." → halt (do NOT proceed to Report)
HARD STOP  → safety constraint failure (negative wall thickness, Re in transition
             zone for critical service, H₂S exposure limit breached in design)
             → halt immediately, print constraint name + actual + limit,
               require explicit user input before any further computation
```

Redesign strategy per failure type, by equipment:

**Shell-and-tube heat exchangers:**
| Failure | Redesign Action |
|---------|-----------------|
| U_calc < U_req | Increase tube count or reduce tube pitch |
| ΔP_shell > limit | Increase baffle spacing or reduce number of baffles |
| Re < 10,000 (turbulent required) | Increase tube-side velocity (reduce tube passes) |
| Wall thickness < ASME min | Increase schedule; flag for material review |

**Packed absorption and stripping columns (absorber and regenerator stripper use same logic):**
| Failure | Redesign Action |
|---------|-----------------|
| Height of transfer unit (HTU) exceeds column height | Increase column height or switch packing to lower HTU |
| Flooding fraction > 70% | Increase column diameter |
| L/G ratio outside operating range | Adjust solvent circulation rate |

**Centrifugal pumps:**
| Failure | Redesign Action |
|---------|-----------------|
| NPSH_available < NPSH_required | Lower pump elevation or increase suction head |
| Operating point outside pump curve | Select next pump size up; flag for vendor confirmation |

**Vessels / separators / flash drums:**
| Failure | Redesign Action |
|---------|-----------------|
| Residence time < minimum (5 min liquid) | Increase vessel diameter or L/D ratio |
| L/D > 5 (economic limit) | Split into two vessels or reduce liquid inventory requirement |

---

## 5. Domain Coverage Map

| Domain | Primary Books (Tier 1/2) | #btw Gap |
|--------|--------------------------|----------|
| Heat Transfer | Kern, Incropera, Coulson & Richardson Vol. 1 | — |
| Mass Transfer / Absorption | Coulson & Richardson Vol. 2, Sinnott | Treybal |
| Thermodynamics | Smith-Van Ness, Poling | — |
| Reaction Engineering | Fogler, Levenspiel | — |
| Process Design | Sinnott & Towler, Peters & Timmerhaus, Turton | — |
| Gas Processing | CSM Gas Treating Notes, BRE papers (Drive) | Kohl & Nielsen, GPSA, Mokhatab |
| Equipment Sizing | Branan Rules of Thumb, Kern | Crane TP-410 |
| Relief Systems | — | API 520/521 |
| Corrosion | Revie Corrosion, BRE Corrosion papers (Drive) | Fontana |
| Process Control | Marlin, Stephanopoulos | Seborg |
| Safety | OSHA H₂S Fact Sheet (Drive), CCPS (partial) | Full CCPS Guidelines |
| Petroleum Refining | Gary Petroleum Refining, Meyers Handbook | — |
| Saudi Standards | — | SAES/SAEP/GI/SAMSS (proprietary — obtain from supervisor) |

---

## 6. Implementation Plan (High Level)

1. **Core orchestrator** (`cheme_brain/orchestrator.py`) — Phase 0 classifier; Phase 1–6 pipeline dispatch; ouroboros retry loop; CLI entry point
2. **Sub-agent wrappers** (`cheme_brain/agents/`) — four agents each returning the standard findings envelope (see §2.2); all agents receive the Phase 0 domain dict
3. **NotebookLM connector** (`cheme_brain/agents/notebooklm_connector.py`) — shell-call wrapper; returns findings envelope; auth error handled with Drive fallback
4. **Drive connector** (`cheme_brain/agents/drive_connector.py`) — `mcp__google-drive__*` search by keyword + folder scope; returns findings envelope
5. **Calculation engine** (`cheme_brain/calc/`) — one module per equipment type: `heat_exchanger.py`, `packed_column.py`, `pump.py`, `vessel.py`. Each module exposes `calculate(inputs: dict, findings: list[Finding]) -> CalcResult` where `CalcResult = { steps: list[Step], outputs: dict, constraints_checked: list[ConstraintResult] }`
6. **Report renderer** (`cheme_brain/report/renderer.py`) — takes `CalcResult` + sub-agent envelopes; writes 7-block markdown to stdout and saves to `C:/Users/MSI/Desktop/ClaudeCodeProject/reports/report_<equipment>_<YYYYMMDD_HHMMSS>.md`. Previous reports are never overwritten (timestamped filenames). Output directory is created if it does not exist.
7. **Constraint checker** (`cheme_brain/verify/checker.py`) — reads `CalcResult.constraints_checked`; returns PASS / FAIL / HARD_STOP with redesign hint dict

**Calculation module interface:**
```python
def calculate(inputs: dict, findings: list[dict]) -> dict:
    """
    inputs: known process variables from Phase 0 + user
    findings: aggregated sub-agent findings (equations, properties, standards)
    returns: {
        "steps": [{"name": str, "equation": str, "variables": dict, "result": float, "units": str, "reference": str}],
        "outputs": {"key": {"value": float, "units": str}},
        "constraints": [{"name": str, "status": "pass"|"fail"|"hard_stop", "actual": float, "limit": float, "redesign_hint": str}]
    }
    """
```

---

## 7. Constraints and Non-Goals

**In scope:**
- Shell-and-tube heat exchangers (TEMA E, F, J types)
- Packed absorption columns (MDEA sweetening absorber)
- Amine regeneration stripper
- Knock-out drums and flash vessels
- Centrifugal pumps (amine circulation)
- Gas/liquid separators

**Out of scope (first version):**
- Dynamic simulation (Aspen HYSYS/Plus integration — outputs fed to simulator as inputs)
- Detailed piping stress analysis
- Electrical classification
- Civil/structural foundation design

---

## 8. Success Criteria

1. Given "design the lean/rich amine heat exchanger," the system produces a complete Block 1–7 report. "Complete" means: DOF = 0 at Phase 4 entry (all variables in the calculation module's `inputs` dict are either user-supplied or populated by sub-agents), and no `?` placeholder symbols appear in Block 5 equations. If DOF > 0 at Phase 3 and no sub-agent can resolve the gap, the system halts and lists exactly which variables are missing before proceeding.
2. Every equation shows name + reference + symbolic form + variable table + numeric result.
3. Constraint violations trigger redesign automatically; safety violations halt with explicit reason.
4. #btw callouts identify the missing book and the specific calculation it would improve.
5. All Saudi Aramco standard references either cite the actual SAES/GI or state the international equivalent with a verification flag.
