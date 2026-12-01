"""
Integration tests proving that incomplete, ambiguous, and question inputs
are stopped at the mandatory validation gate BEFORE evidence retrieval or DeBERTa NLI
across /api/analyze-claim, /api/analyze, and /api/verify-claim.
"""
import sys
from pathlib import Path
from unittest.mock import patch, AsyncMock, MagicMock

sys.path.insert(0, str(Path(__file__).parents[1]))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

INCOMPLETE_INPUTS = [
    "National Science Day is on",
    "national science day is on",
    "The Earth revolves around",
    "Water boils at",
    "The capital of India is",
    "Albert Einstein discovered",
    "India won the",
    "The population of India is",
]

AMBIGUOUS_INPUTS = [
    "It happened yesterday.",
    "He won the award.",
    "The temperature is 100.",
]

QUESTION_INPUTS = [
    "When is National Science Day celebrated?",
    "Who discovered gravity?",
    "What is the capital of Karnataka?",
]


def test_incomplete_never_reaches_retrieval_or_nli():
    with patch("app.services.fact_checker.search_independent_evidence", new_callable=AsyncMock) as mock_search, \
         patch("models.nli_verifier.verify", new_callable=MagicMock) as mock_nli:

        for text in INCOMPLETE_INPUTS:
            # 1. /api/analyze-claim
            r1 = client.post("/api/analyze-claim", json={"claim_text": text})
            assert r1.status_code == 200, r1.text
            d1 = r1.json()
            c1 = d1["claims"][0]
            assert c1["input_type"] == "INCOMPLETE", f"{text!r} -> {c1}"
            assert c1["student_status"] == "Incomplete Statement", f"{text!r} -> {c1}"
            assert c1["deberta_verdict"] == "NOT_ENOUGH_INFO"
            assert c1["classification"] not in ("Supported by evidence", "Contradicted by evidence")
            assert d1["overall_evidence_assessment"] != "Strong Evidence Support"

            # 2. /api/analyze with selected_text
            r2 = client.post("/api/analyze", json={"url": "https://example.com", "title": "Test", "content": text, "selected_text": text})
            assert r2.status_code == 200
            assert r2.json()["claims"][0]["input_type"] == "INCOMPLETE"

            # 3. /api/verify-claim
            r3 = client.post("/api/verify-claim", json={"claim": text})
            assert r3.status_code == 200
            d3 = r3.json()
            assert d3["verdict"] == "INCOMPLETE_CLAIM", f"{text!r} -> {d3}"
            assert d3["supporting_evidence"] == []
            assert d3["contradicting_evidence"] == []

        mock_search.assert_not_called()
        mock_nli.assert_not_called()


def test_ambiguous_and_questions_never_reach_retrieval_or_nli():
    with patch("app.services.fact_checker.search_independent_evidence", new_callable=AsyncMock) as mock_search, \
         patch("models.nli_verifier.verify", new_callable=MagicMock) as mock_nli:

        for text in AMBIGUOUS_INPUTS:
            r = client.post("/api/analyze-claim", json={"claim_text": text})
            assert r.status_code == 200
            c = r.json()["claims"][0]
            assert c["input_type"] == "AMBIGUOUS", f"{text!r} -> {c}"
            assert c["student_status"] == "Needs Clarification"

        for text in QUESTION_INPUTS:
            r = client.post("/api/analyze-claim", json={"claim_text": text})
            assert r.status_code == 200
            c = r.json()["claims"][0]
            assert c["input_type"] == "QUESTION", f"{text!r} -> {c}"
            assert c["student_status"] == "Question / Information Request"

        mock_search.assert_not_called()
        mock_nli.assert_not_called()


def test_complete_claims_and_variations_pass_validation_gate():
    from app.services.input_analyzer import analyze_user_input

    complete_cases = [
        "National Science Day is celebrated on 28 February.",
        "The Earth revolves around the Sun.",
        "Water boils at 100°C at standard atmospheric pressure.",
        "Bengaluru is the capital of Karnataka.",
        "India won the 2011 Cricket World Cup.",
        "INDIA WON THE 2011 CRICKET WORLD CUP.",
        "india did not win the 2015 cricket world cup.",
        "national maths day is on 12tth december",
    ]
    for text in complete_cases:
        res = analyze_user_input(text, is_full_article=False)
        assert res.should_verify is True, f"Expected should_verify=True for {text!r}, got {res}"

    multi = analyze_user_input(
        "India won the 2011 Cricket World Cup. Australia won the 2015 Cricket World Cup.",
        is_full_article=False,
    )
    assert multi.should_verify is True and multi.input_type == "MULTIPLE_CLAIMS"
    assert len(multi.extracted_claims) == 2


if __name__ == "__main__":
    test_incomplete_never_reaches_retrieval_or_nli()
    test_ambiguous_and_questions_never_reach_retrieval_or_nli()
    test_complete_claims_and_variations_pass_validation_gate()
    print("All FastAPI mandatory-gate integration tests passed!")
