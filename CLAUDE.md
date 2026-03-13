# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository

Main project for ChemE Brain — a 6-phase Python pipeline that answers chemical engineering design questions using NotebookLM (textbook lookup), Drive (reference search), and domain calculation modules.

## ChemE Brain — Build & Test

```bash
# Run all tests (from project root)
python -m pytest --tb=short -q

# Run specific module tests
python -m pytest tests/agents/ -v
python -m pytest tests/calc/ -v
python -m pytest tests/verify/ -v
python -m pytest tests/report/ -v
python -m pytest tests/test_integration.py -v

# Run ChemE Brain CLI (requires HYSYS/NotebookLM for live agents)
python -m cheme_brain.main "design a shell-and-tube lean/rich amine heat exchanger"

# Run with extra inputs
python -m cheme_brain.main "design a centrifugal pump" --extra '{"Q": 0.01, "delta_P": 500000}'
```

## Architecture

```
Phase 0 → classify_request()        (orchestrator.py)
Phase 1 → 4 agents in parallel      (agents/source_researcher, property_fetcher, standards_checker, example_hunter)
Phase 2 → run_gap_check() / DOF     (orchestrator.py)
Phase 3 → _dispatch_calc()          (calc/heat_exchanger, packed_column, pump, vessel)
Phase 4 → check() — Ouroboros loop  (verify/checker.py) → PASS/FAIL/HARD_STOP
Phase 5 → render()                  (report/renderer.py) → 7-block markdown
```

### Key conventions
- All calc modules: `calculate(inputs: dict, findings: List[Finding]) -> CalcResult`
- All agents: `run(domain_dict: dict) -> AgentResult`
- Confidence tiers: high ≥ medium > low — only medium+ resolves DOF variables
- HARD_STOP means "do not proceed — redesign required" (e.g. temperature cross)
- Agent failures are non-fatal: findings list stays empty, gaps are reported

### Active branch
`feature/cheme-brain` — 82 tests passing as of 2026-03-13

## Git Workflow

**Claude Code must commit and push after every meaningful unit of work** — no exceptions. This ensures work is never lost and the GitHub remote always reflects current progress.

- Commit at natural checkpoints: after adding a feature, fixing a bug, updating config, or any non-trivial edit.
- Always push immediately after committing (`git push`).
- Use conventional commit prefixes:
  - `feat:` new features
  - `fix:` bug fixes
  - `refactor:` code restructuring
  - `docs:` documentation changes
  - `chore:` tooling/config changes
- Commit messages should be concise and describe *what changed and why*, not just *what files changed*.
