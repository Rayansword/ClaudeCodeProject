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
