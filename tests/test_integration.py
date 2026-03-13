"""Integration test for the full orchestrate() pipeline (agents mocked)."""
import pytest
from unittest.mock import patch
from cheme_brain.agents.base import AgentResult, Finding
from cheme_brain.orchestrator import orchestrate


_MOCK_FINDINGS = [
    Finding("U_value", "parameter", "850", "W/m2K", "mock", "high"),
]
_MOCK_RESULT = AgentResult(agent="mock", status="ok", findings=_MOCK_FINDINGS, gaps=[])


def _mock_run(domain_dict):
    return _MOCK_RESULT


@pytest.fixture
def mock_agents():
    with patch("cheme_brain.orchestrator.run_source", _mock_run), \
         patch("cheme_brain.orchestrator.run_properties", _mock_run), \
         patch("cheme_brain.orchestrator.run_standards", _mock_run), \
         patch("cheme_brain.orchestrator.run_examples", _mock_run):
        yield


def test_orchestrate_unknown_domain():
    report = orchestrate("design a nuclear reactor")
    assert "not recognised" in report.lower() or "Equipment type" in report


def test_orchestrate_heat_exchanger_no_inputs(mock_agents):
    # No temperatures provided → calc will fail gracefully (missing inputs)
    report = orchestrate("design a shell-and-tube heat exchanger")
    # Should return a report string, not raise
    assert isinstance(report, str)
    assert len(report) > 50


def test_orchestrate_heat_exchanger_with_inputs(mock_agents):
    extra = {
        "Q": 1e6, "T_hot_in": 120.0, "T_hot_out": 60.0,
        "T_cold_in": 30.0, "T_cold_out": 80.0,
    }
    report = orchestrate("design a shell-and-tube heat exchanger", extra)
    assert "PASS" in report or "FAIL" in report or "HARD_STOP" in report
    assert "Verdict" in report


def test_orchestrate_pump_with_inputs(mock_agents):
    extra = {"Q": 0.01, "delta_P": 500e3, "rho": 1000.0, "delta_z": 10.0, "eta": 0.75, "NPSH_available": 5.0}
    report = orchestrate("design a centrifugal pump", extra)
    assert "Verdict" in report


def test_orchestrate_returns_markdown(mock_agents):
    extra = {
        "Q": 1e6, "T_hot_in": 120.0, "T_hot_out": 60.0,
        "T_cold_in": 30.0, "T_cold_out": 80.0,
    }
    report = orchestrate("design a shell-and-tube heat exchanger", extra)
    assert report.startswith("#")  # markdown starts with heading
