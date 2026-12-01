"""
Automated tests for CredLearn AI's claim extraction, query normalization,
DeBERTa NLI consistency across case/punctuation variations, and verdict aggregation.
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from app.services.claim_extractor import (
    extract_claims_heuristic,
    extract_claims_from_selection,
)
from app.services.text_normalizer import (
    normalize_claim_text,
    canonicalize_for_verification,
    normalize_search_query,
)
from app.services.fact_checker import analyze_article
from models.nli_verifier import verify as nli_verify


def test_byline_removal_example():
    text = "Laura Bicker, China correspondent. China announced a new policy in 2025."
    claims = extract_claims_from_selection(text)
    assert len(claims) == 1, f"Expected 1 claim, got {claims}"
    assert claims[0] == "China announced a new policy in 2025.", f"Unexpected: {claims[0]}"
    assert "Laura Bicker" not in claims[0]


def test_compound_splitting_and_abbreviations():
    text = (
        "By John Doe - Staff Reporter. "
        "Dr. Smith reported 3.5% growth in the U.S. economy in 2024, "
        "and NASA launched a new climate satellite in March 2025. "
        "I think this is the best outcome ever! "
        "Subscribe now. "
        "NASA launched a new climate satellite in March 2025."
    )
    claims = extract_claims_heuristic(text, title="Breaking News")
    assert len(claims) == 2, f"Expected 2 atomic deduplicated claims, got: {claims}"
    assert any("Dr. Smith reported 3.5% growth in the U.S. economy in 2024." in c for c in claims), claims
    assert any("NASA launched a new climate satellite in March 2025." in c for c in claims), claims
    assert not any("I think" in c for c in claims), claims
    assert not any("John Doe" in c for c in claims), claims
    assert not any("Subscribe" in c for c in claims), claims


def test_case_and_punctuation_normalization():
    variants = [
        "India won the 2011 Cricket World Cup.",
        "INDIA WON THE 2011 CRICKET WORLD CUP.",
        "india won the 2011 cricket world cup.",
        "   iNdIa   WoN   tHe   2011   cRiCkEt   wOrLd   cUp!!!   ",
    ]
    queries = [normalize_search_query(v) for v in variants]
    assert len(set(queries)) == 1, f"Search queries diverged: {queries}"
    assert queries[0] == "india won the 2011 cricket world cup"

    extracted = [canonicalize_for_verification(extract_claims_from_selection(v)[0]) for v in variants]
    assert len(set(extracted)) == 1, f"Extracted claims diverged: {extracted}"

    # Multi-sentence splitting must work identically for uppercase, lowercase, and normal case
    multi_variants = [
        "India won the 2011 Cricket World Cup. Australia won the 2015 Cricket World Cup.",
        "INDIA WON THE 2011 CRICKET WORLD CUP. AUSTRALIA WON THE 2015 CRICKET WORLD CUP.",
        "india won the 2011 cricket world cup. australia won the 2015 cricket world cup.",
    ]
    for mv in multi_variants:
        split_claims = extract_claims_from_selection(mv)
        assert len(split_claims) == 2, f"Expected 2 split claims for {mv!r}, got {split_claims}"


def test_preserves_numbers_dates_and_negations():
    neg = "India did NOT win the 2015 Cricket World Cup."
    q = normalize_search_query(neg)
    assert "not" in q.split(), f"Negation lost in query: {q}"
    assert "2015" in q.split(), f"Year lost in query: {q}"
    assert normalize_claim_text("  Water   boils  at  100  degrees   Celsius . ") == "Water boils at 100 degrees Celsius."


def test_nli_consistency_true_false_unknown():
    evidence_supported = "India won the 2011 ICC Cricket World Cup final by defeating Sri Lanka by 6 wickets in Mumbai."
    true_variants = [
        "India won the 2011 Cricket World Cup.",
        "INDIA WON THE 2011 CRICKET WORLD CUP.",
        "india won the 2011 cricket world cup.",
        "  iNdIa  wOn  tHe  2011  cRiCkEt  wOrLd  cUp!! ",
    ]
    true_results = [nli_verify(v, evidence_supported) for v in true_variants]
    assert all(r["verdict"] == "SUPPORTED" for r in true_results), true_results
    assert len({r["confidence"] for r in true_results}) == 1, f"Confidence varied by casing: {true_results}"

    false_variants = [
        "India did not win the 2011 Cricket World Cup.",
        "INDIA DID NOT WIN THE 2011 CRICKET WORLD CUP.",
        "india did not win the 2011 cricket world cup.",
    ]
    false_results = [nli_verify(v, evidence_supported) for v in false_variants]
    assert all(r["verdict"] == "REFUTED" for r in false_results), false_results
    assert len({r["confidence"] for r in false_results}) == 1, f"Confidence varied by casing: {false_results}"

    # Unknown / insufficient evidence must never force a SUPPORTED or REFUTED verdict
    unrelated_ev = "Photosynthesis is the process by which green plants convert sunlight into chemical energy."
    unknown_variants = [
        "India won the 2011 Cricket World Cup.",
        "INDIA WON THE 2011 CRICKET WORLD CUP.",
        "india won the 2011 cricket world cup.",
    ]
    for uv in unknown_variants:
        res_unrel = nli_verify(uv, unrelated_ev)
        assert res_unrel["verdict"] == "NOT_ENOUGH_INFO", res_unrel
        res_none = nli_verify(uv, None)
        assert res_none["verdict"] == "NOT_ENOUGH_INFO", res_none


def test_unknown_claim_not_marked_misleading():
    report = asyncio.run(
        analyze_article(
            url="https://example.org/science-note",
            title="New Observation",
            content="Researchers at Zurich Institute measured a 12% increase in local solar output in 2024.",
        )
    )
    assert len(report.claims) >= 1
    assert report.claims[0].classification == "Unverified / insufficient evidence", (
        f"Expected Unverified, got {report.claims[0].classification}"
    )
    assert report.has_warning is False


def test_known_contradicted_and_supported_demos():
    misinfo = asyncio.run(
        analyze_article(
            url="https://health-blog.example/miracle",
            title="Himalayan Berry Cures Diabetes Overnight",
            content="A rare Himalayan berry completely cures Type 2 diabetes within 48 hours.",
        )
    )
    assert misinfo.claims[0].classification == "Contradicted by evidence"
    assert misinfo.has_warning is True

    verified = asyncio.run(
        analyze_article(
            url="https://science.example/jwst",
            title="Webb Telescope Detects Water Vapor",
            content="NASA's James Webb Space Telescope detected water vapor in the atmosphere of exoplanet WASP-96b.",
        )
    )
    assert verified.claims[0].classification == "Supported by evidence"
    assert verified.claims[0].deberta_verdict == "SUPPORTED"
    assert verified.has_warning is False


def test_gemini_missing_key_and_error_handling():
    from app.services.gemini_service import (
        explain_verification_with_gemini,
        ask_credlearn_with_gemini,
        simplify_topic_with_gemini,
        generate_quiz_with_gemini,
    )
    from app.config import settings
    import os

    orig_setting = settings.GEMINI_API_KEY
    orig_env = os.environ.get("GEMINI_API_KEY")
    try:
        settings.GEMINI_API_KEY = ""
        os.environ.pop("GEMINI_API_KEY", None)

        ev = [{"source_name": "NASA", "source_url": "https://nasa.gov", "stance": "SUPPORTS", "snippet": "Water vapor detected."}]
        for coro in (
            explain_verification_with_gemini("JWST detected water vapor.", "SUPPORTED", "high", ev),
            ask_credlearn_with_gemini("JWST detected water vapor.", "SUPPORTED", ev, "Explain the evidence"),
            simplify_topic_with_gemini("JWST detected water vapor.", "SUPPORTED", ev),
            generate_quiz_with_gemini("JWST detected water vapor.", "SUPPORTED", ev),
        ):
            res = asyncio.run(coro)
            assert res["ok"] is False
            assert res["error_code"] == "MISSING_API_KEY"
            assert "GEMINI_API_KEY" in res["error"]

        # Simulate API failure / rate limit with a fake key
        settings.GEMINI_API_KEY = "invalid-test-key-for-error-check"
        from unittest.mock import patch, MagicMock
        with patch("google.genai.Client") as mock_client:
            mock_inst = MagicMock()
            mock_inst.models.generate_content.side_effect = RuntimeError("429 RESOURCE_EXHAUSTED quota")
            mock_client.return_value = mock_inst
            res_err = asyncio.run(explain_verification_with_gemini("JWST detected water vapor.", "SUPPORTED", "high", ev))
            assert res_err["ok"] is False
            assert res_err["error_code"] == "RATE_LIMIT"
    finally:
        settings.GEMINI_API_KEY = orig_setting
        if orig_env is not None:
            os.environ["GEMINI_API_KEY"] = orig_env


if __name__ == "__main__":
    test_byline_removal_example()
    test_compound_splitting_and_abbreviations()
    test_case_and_punctuation_normalization()
    test_preserves_numbers_dates_and_negations()
    test_nli_consistency_true_false_unknown()
    test_unknown_claim_not_marked_misleading()
    test_known_contradicted_and_supported_demos()
    test_gemini_missing_key_and_error_handling()
    print("All 8 verification & Gemini pipeline tests passed!")
