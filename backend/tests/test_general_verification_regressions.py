"""
Regression tests for CredLearn AI general fact-verification engine improvements.
Covers:
  - Sports milestone vs exact vs format-mismatch claims
  - Comma-formatted numbers and unit multipliers
  - Biographical lifespan notation (born/died)
  - Mathematical expression evaluation
  - Approximate & at-most numerical bounds
  - Query generation & input classification
"""
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.evidence_validator import (
    check_proposition_alignment,
    classify_numerical_mode,
    evaluate_math_claim,
    extract_numeric_floats,
    extract_years,
)
from app.services.input_analyzer import analyze_user_input, detect_claim_type
from app.services.search_service import build_search_queries
from models.nli_verifier import verify as nli_verify


def test_milestone_vs_exact_sports_runs():
    claim_milestone = "Virat Kohli scored 2000 Test runs."
    claim_exact = "Virat Kohli scored exactly 2000 Test runs."
    ev_higher = "Virat Kohli is an Indian cricketer who has scored 9,230 runs in Test cricket."
    ev_odi_only = "Virat Kohli has scored 13,906 runs in ODI cricket."

    assert classify_numerical_mode(claim_milestone) == "at_least"
    assert classify_numerical_mode(claim_exact) == "exact"
    assert extract_years(claim_milestone) == set()
    assert 9230.0 in extract_numeric_floats(ev_higher)

    r_sup = nli_verify(claim_milestone, ev_higher)
    assert r_sup["verdict"] == "SUPPORTED", r_sup

    r_exact = nli_verify(claim_exact, ev_higher)
    assert r_exact["verdict"] != "SUPPORTED", r_exact

    r_odi = nli_verify(claim_milestone, ev_odi_only)
    assert r_odi["verdict"] == "NOT_ENOUGH_INFO", r_odi
    assert r_odi.get("reason") == "sports_format_mismatch"


def test_milestone_contradicted_by_lower_career_total():
    claim = "Virat Kohli scored 15000 Test runs."
    ev = "Virat Kohli finished his Test career with a total of 9,230 runs in Test cricket."
    r = nli_verify(claim, ev)
    assert r["verdict"] == "REFUTED", r


def test_biographical_lifespan_born_and_died():
    ev = "Albert Einstein (14 March 1879 – 18 April 1955) was a German-born theoretical physicist. His relative Löb Sontheimer (1745–1831) lived earlier."
    r_ok = nli_verify("Albert Einstein was born in 1879.", ev)
    assert r_ok["verdict"] == "SUPPORTED", r_ok

    r_bad = nli_verify("Albert Einstein was born in 1899.", ev)
    assert r_bad["verdict"] == "REFUTED", r_bad

    r_died = nli_verify("Albert Einstein died in 1955.", ev)
    assert r_died["verdict"] == "SUPPORTED", r_died


def test_approximate_and_multiplier_numbers():
    al_approx = check_proposition_alignment(
        "The event attracted approximately 1000 attendees.",
        "Organizers reported that 960 attendees joined the event.",
    )
    assert al_approx["allow_supported"] is True and al_approx["numerical_satisfied"] is True

    vals = extract_numeric_floats("The city has a population of 2.5 million residents.")
    assert 2_500_000.0 in vals


def test_mathematical_expression_verifier():
    assert detect_claim_type("2 + 2 = 4.") == "mathematical_expression"
    assert evaluate_math_claim("2 + 2 = 4.")["supported"] is True
    assert evaluate_math_claim("2 + 2 = 5.")["supported"] is False
    assert evaluate_math_claim("The square root of 144 is 12.")["supported"] is True
    assert evaluate_math_claim("15% of 200 equals 30.")["supported"] is True
    assert evaluate_math_claim("Albert Einstein was born in 1879.") is None


def test_search_query_generation_and_input_gates():
    qs = build_search_queries("Virat Kohli scored 2000 Test runs.")
    assert len(qs) >= 2
    assert any("cricket" in q and "test" in q for q in qs), qs

    assert analyze_user_input("2 + 2 = 4.").should_verify is True
    assert analyze_user_input("national science day is on").should_verify is False
    assert analyze_user_input("Who invented the telephone?").input_type == "QUESTION"
    assert analyze_user_input("I think pizza is the best food.").input_type == "OPINION"


def test_analyze_endpoint_validation_preserves_400():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    r = client.post("/api/analyze", json={"url": "https://example.com", "title": "", "content": ""})
    assert r.status_code == 400, r.text

