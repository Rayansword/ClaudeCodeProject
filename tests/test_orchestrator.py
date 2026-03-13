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
