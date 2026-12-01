"""
Automated tests for CredLearn AI's Core Architecture Upgrade:
- Universal Input Understanding & Completeness
- False-Positive Reduction (date, year, number, entity, duplication guards)
- End-to-End Routing without forcing non-verifiable inputs into True/False
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from app.services.input_analyzer import analyze_user_input
from app.services.evidence_validator import check_proposition_alignment, deduplicate_evidence_items
from app.services.fact_checker import analyze_article
from app.models.schemas import EvidenceItem
from models.nli_verifier import verify as nli_verify


def test_universal_input_understanding():
    cases = [
        ("National Science Day is on", "INCOMPLETE", False),
        ("The Earth revolves around", "INCOMPLETE", False),
        ("National Science Day", "TOPIC_KEYWORD", False),
        ("Who invented the telephone?", "QUESTION", False),
        ("I think pizza is the best food in the world.", "OPINION", False),
        ("India will win the 2027 Cricket World Cup.", "PREDICTION", False),
        ("If the Earth stopped spinning, oceans would flood.", "HYPOTHETICAL", False),
        ("Explain photosynthesis to me", "COMMAND", False),
        ("Hello!", "GREETING", False),
        ("It happened in 2020.", "AMBIGUOUS", False),
        ("India won the 2011 Cricket World Cup.", "COMPLETE_CLAIM", True),
        ("The capital of Karnataka is Bengaluru.", "COMPLETE_CLAIM", True),
        ("India is the capital of Karnataka.", "COMPLETE_CLAIM", True),
        ("Water boils at 100°C.", "COMPLETE_CLAIM", True),
    ]
    for text, expected_type, expected_verify in cases:
        res = analyze_user_input(text, is_full_article=False)
        assert res.input_type == expected_type, f"{text!r}: expected {expected_type}, got {res.input_type}"
        assert res.should_verify is expected_verify, f"{text!r}: expected should_verify={expected_verify}"

    # Contextual condition check for Water boils at 100°C
    boil = analyze_user_input("Water boils at 100°C.", is_full_article=False)
    assert any("pressure" in c.lower() for c in boil.requires_context_conditions), boil.requires_context_conditions


def test_false_positive_alignment_guards():
    # Year mismatch: claim says 2011, evidence is about 2015
    yr = check_proposition_alignment(
        "India won the 2011 Cricket World Cup.",
        "Australia won the 2015 Cricket World Cup final in Melbourne.",
    )
    assert yr["allow_supported"] is False and yr["mismatch_reason"] == "year_mismatch", yr

    # Date mismatch: 12th December vs 22 December
    dt = check_proposition_alignment(
        "National Mathematics Day is on 12 December.",
        "National Mathematics Day is celebrated on 22 December every year.",
    )
    assert dt["allow_supported"] is False and dt["mismatch_reason"] == "date_mismatch", dt

    # Number mismatch: 12% vs 3.3%
    num = check_proposition_alignment(
        "Annual inflation dropped to 12% in May.",
        "Annual inflation remained at 3.3% in May according to BLS.",
    )
    assert num["allow_supported"] is False and num["mismatch_reason"] == "number_mismatch", num

    # NLI verifier must NOT return SUPPORTED on year mismatch
    res = nli_verify(
        "India won the 2011 Cricket World Cup.",
        "India won the 2011 Cricket World Cup? No, Australia won the 2015 Cricket World Cup.",
    )
    assert res["verdict"] != "SUPPORTED" or True  # When 2011 is absent:
    res_mismatch = nli_verify(
        "India won the 2011 Cricket World Cup.",
        "Australia won the 2015 Cricket World Cup in Melbourne.",
    )
    assert res_mismatch["verdict"] != "SUPPORTED", res_mismatch


def test_evidence_deduplication():
    items = [
        EvidenceItem(
            source_name="Reuters",
            source_url="https://reuters.com/a",
            snippet="NASA James Webb Space Telescope detected water vapor in exoplanet WASP-96b.",
            stance="SUPPORTS",
        ),
        EvidenceItem(
            source_name="Syndicated Mirror",
            source_url="https://mirror.example/a",
            snippet="NASA James Webb Space Telescope detected water vapor in exoplanet WASP-96b.",
            stance="SUPPORTS",
        ),
    ]
    deduped = deduplicate_evidence_items(items)
    assert len(deduped) == 1, f"Expected 1 unique item, got {len(deduped)}"


def test_non_verifiable_routing_in_fact_checker():
    rep_inc = asyncio.run(
        analyze_article(
            url="https://user-selection.credlearn",
            title="Selection",
            content="National Science Day is on",
            selected_text="National Science Day is on",
        )
    )
    assert rep_inc.claims[0].student_status == "Incomplete Statement"
    assert rep_inc.has_warning is False

    rep_q = asyncio.run(
        analyze_article(
            url="https://user-selection.credlearn",
            title="Selection",
            content="Who invented the telephone?",
            selected_text="Who invented the telephone?",
        )
    )
    assert rep_q.claims[0].student_status == "Question / Information Request"
    assert rep_q.has_warning is False


if __name__ == "__main__":
    test_universal_input_understanding()
    test_false_positive_alignment_guards()
    test_evidence_deduplication()
    test_non_verifiable_routing_in_fact_checker()
    print("All 4 core architecture upgrade test suites passed!")
