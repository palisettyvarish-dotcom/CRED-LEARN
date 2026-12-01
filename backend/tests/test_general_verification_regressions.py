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


def test_deberta_nli_casing_consistency():
    # Premise and hypothesis must produce consistent entailment/contradiction/neutral regardless of casing
    r_ent = nli_verify("The Eiffel Tower is located in Paris.", "The Eiffel Tower is located in Paris, France.")
    assert r_ent["verdict"] == "SUPPORTED" and r_ent["confidence"] >= 0.90, r_ent

    r_con = nli_verify("The Eiffel Tower is located in Berlin, Germany.", "The Eiffel Tower is located in Paris, France.")
    assert r_con["verdict"] == "REFUTED" and r_con["confidence"] >= 0.90, r_con

    r_neu = nli_verify("The Eiffel Tower was completed in 1889.", "The Eiffel Tower is located in Paris, France.")
    assert r_neu["verdict"] == "NOT_ENOUGH_INFO", r_neu


def test_outline_without_subject_cannot_contradict():
    r = nli_verify(
        "Jupiter is the largest planet in the Solar System.",
        "The following outline is provided as an overview of and topical guide to the Solar System.",
    )
    assert r["verdict"] == "NOT_ENOUGH_INFO", r


def test_earth_water_cycle_cannot_refute_nasa_esa_exoplanet_claim():
    claim = (
        "International teams from NASA and the European Space Agency confirmed that while the "
        "planet's scorching 1,000-degree surface precludes liquid oceans, atmospheric water vapor is abundant."
    )
    earth_water = (
        "In all, the Earth's water content is about 1.39 billion cubic kilometers (331 million cubic miles), "
        "with the bulk of it, about 96.5%, being in the global oceans."
    )
    r = nli_verify(claim, earth_water)
    assert r["verdict"] == "NOT_ENOUGH_INFO", r


def test_superlative_exception_refutes_unqualified_claim():
    claim = "The Atlantic Ocean is the largest ocean on Earth."
    for qualified in [
        "After the Pacific Ocean, the Atlantic Ocean is the largest ocean on Earth.",
        "The Atlantic is the largest ocean after the Pacific.",
        "Second only to the Pacific, the Atlantic is the largest ocean.",
        "Behind the Pacific, the Atlantic is the largest ocean.",
        "The Pacific is the largest ocean, followed by the Atlantic.",
    ]:
        r = nli_verify(claim, qualified)
        assert r["verdict"] == "REFUTED", f"Expected REFUTED for {qualified!r}, got {r}"

    r_valid = nli_verify("The Atlantic is the largest ocean.", "The Atlantic is the largest ocean.")
    assert r_valid["verdict"] == "SUPPORTED", r_valid


def test_entity_mismatch_and_indirect_reference():
    # Pronoun/single-entity indirect reference should NOT be blocked by named-entity guard
    r_ind = nli_verify(
        "The telescope detected water vapor on the exoplanet.",
        "Using infrared spectroscopy, the observatory detected water vapor in the exoplanet's atmosphere.",
    )
    assert r_ind["verdict"] == "SUPPORTED", r_ind

    # Unrelated subject sharing generic words ('water', 'oceans') must NOT refute NASA/ESA claim
    r_unrel = nli_verify(
        "NASA and ESA confirmed water vapor in WASP-96b's atmosphere.",
        "Earth's oceans hold 96.5% of the planet's water.",
    )
    assert r_unrel["verdict"] == "NOT_ENOUGH_INFO", r_unrel


def test_mixed_supported_and_refuted_article_overall_classification():
    import asyncio
    from unittest.mock import AsyncMock, patch
    from app.models.schemas import EvidenceItem
    from app.services.fact_checker import analyze_article

    async def fake_search(claim_text: str, domain_context=None):
        if "paris" in claim_text.lower():
            return [EvidenceItem(
                source_name="Atlas", source_url="https://example.org/paris",
                published_date="Encyclopedic Reference",
                snippet="Paris is the capital city of France.",
                stance="CONTEXT", reliability_tier="established_press",
            )]
        return [EvidenceItem(
            source_name="Atlas", source_url="https://example.org/aus",
            published_date="Encyclopedic Reference",
            snippet="Canberra is the capital city of Australia, not Sydney.",
            stance="CONTEXT", reliability_tier="established_press",
        )]

    with patch("app.services.fact_checker.search_independent_evidence", side_effect=fake_search):
        rep = asyncio.run(analyze_article(
            url="https://example.org/mix",
            title="World Capitals",
            content="Paris is the capital of France. Sydney is the capital of Australia.",
        ))
        assert rep.overall_evidence_assessment == "Partially Supported with Context Needed", rep.overall_evidence_assessment
        verdicts = [c.verdict for c in rep.claims]
        assert "SUPPORTED" in verdicts and "REFUTED" in verdicts, verdicts

