"""
Automated tests for CredLearn AI's 4-way Evidence Classification & False-Contradiction Prevention:
  - SUPPORTS, CONTRADICTS, CONTEXT, NEUTRAL/IRRELEVANT
  - Contextual evidence never placed in contradicting_evidence
  - Verdict aggregation ignores contextual-only counts
"""
import asyncio
import sys
from pathlib import Path
from unittest.mock import patch, AsyncMock

sys.path.insert(0, str(Path(__file__).parents[1]))

from app.models.schemas import EvidenceItem
from app.services.fact_checker import analyze_article, _classify_live_evidence_with_nli
from models.nli_verifier import verify as nli_verify


def test_contextual_vs_contradicting_nli():
    # 1. Contextual background must NOT become REFUTED
    ctx_cases = [
        (
            "Mount Everest is the highest mountain on Earth.",
            "The Himalayas are a mountain range in Asia separating the Indian subcontinent from the Tibetan Plateau.",
        ),
        (
            "The Earth revolves around the Sun.",
            "The Earth has one natural satellite called the Moon.",
        ),
        (
            "Bengaluru is the capital of Karnataka.",
            "Karnataka is a state in southern India.",
        ),
        # Weak/different-person entity overlap
        (
            "Albert Einstein developed the theory of relativity in 1905.",
            "Albert Brooks is an American actor and filmmaker born in 1947.",
        ),
        # Unrelated evidence
        (
            "Water boils at 100°C at standard atmospheric pressure.",
            "The Amazon rainforest produces a large share of South America's rainfall.",
        ),
    ]
    for claim, ev in ctx_cases:
        r = nli_verify(claim, ev)
        assert r["verdict"] == "NOT_ENOUGH_INFO", f"False support/contradiction for {claim!r} | {ev!r}: {r}"

    # 2. Direct contradiction (competing singular role)
    r_conflict = nli_verify(
        "Bengaluru is the capital of Karnataka.",
        "Mysuru is the capital of Karnataka.",
    )
    assert r_conflict["verdict"] == "REFUTED", f"Expected REFUTED for competing capital, got {r_conflict}"

    # 3. Direct support
    r_sup = nli_verify(
        "India won the 2011 Cricket World Cup.",
        "India won the 2011 ICC Cricket World Cup final by defeating Sri Lanka by 6 wickets.",
    )
    assert r_sup["verdict"] == "SUPPORTED", r_sup

    # 4. Negation contradiction
    r_neg = nli_verify(
        "India did not win the 2011 Cricket World Cup.",
        "India won the 2011 ICC Cricket World Cup final in Mumbai.",
    )
    assert r_neg["verdict"] == "REFUTED", r_neg


def test_contextual_sources_separated_in_fact_checker():
    mock_evidence = [
        EvidenceItem(
            source_name="Wikipedia: Himalayas",
            source_url="https://en.wikipedia.org/wiki/Himalayas",
            published_date="Encyclopedic Reference",
            snippet="The Himalayas are a mountain range in Asia separating the Indian subcontinent from the Tibetan Plateau.",
            stance="CONTEXT",
            reliability_tier="established_press",
        ),
        EvidenceItem(
            source_name="Wikipedia: Mount Everest",
            source_url="https://en.wikipedia.org/wiki/Mount_Everest",
            published_date="Encyclopedic Reference",
            snippet="Mount Everest is Earth's highest mountain above sea level, located in the Mahalangur Himal sub-range.",
            stance="CONTEXT",
            reliability_tier="established_press",
        ),
    ]

    with patch("app.services.fact_checker.search_independent_evidence", new_callable=AsyncMock, return_value=mock_evidence):
        report = asyncio.run(
            analyze_article(
                url="https://user-selection.credlearn",
                title="Mountain Claim",
                content="Mount Everest is the highest mountain on Earth.",
                selected_text="Mount Everest is the highest mountain on Earth.",
            )
        )
        c = report.claims[0]
        # Himalayas must NEVER be in contradicting_evidence
        assert len(c.contradicting_evidence) == 0, f"Contextual source leaked into contradicting: {c.contradicting_evidence}"
        assert any("Himalayas" in e.source_name for e in c.contextual_evidence), c.contextual_evidence


def test_contextual_only_never_forces_supported_or_contradicted():
    only_ctx = [
        EvidenceItem(
            source_name="Context 1",
            source_url="https://example.org/1",
            published_date="Encyclopedic Reference",
            snippet="Karnataka is a state in southern India.",
            stance="CONTEXT",
            reliability_tier="established_press",
        ),
        EvidenceItem(
            source_name="Context 2",
            source_url="https://example.org/2",
            published_date="Encyclopedic Reference",
            snippet="Southern India has several major technology hubs.",
            stance="CONTEXT",
            reliability_tier="established_press",
        ),
    ]
    with patch("app.services.fact_checker.search_independent_evidence", new_callable=AsyncMock, return_value=only_ctx):
        report = asyncio.run(
            analyze_article(
                url="https://user-selection.credlearn",
                title="State Claim",
                content="Bengaluru is the capital of Karnataka.",
                selected_text="Bengaluru is the capital of Karnataka.",
            )
        )
        c = report.claims[0]
        assert c.classification == "Unverified / insufficient evidence", c.classification
        assert len(c.contradicting_evidence) == 0
        assert len(c.contextual_evidence) >= 1


def test_conflicting_sources_yield_mixed_evidence():
    mixed = [
        EvidenceItem(
            source_name="Source A",
            source_url="https://example.org/a",
            published_date="2024-01-01",
            snippet="Study A found the supplement lowered blood sugar.",
            stance="SUPPORTS",
            reliability_tier="established_press",
        ),
        EvidenceItem(
            source_name="Source B",
            source_url="https://example.org/b",
            published_date="2024-02-01",
            snippet="Study B found the supplement had no effect on blood sugar.",
            stance="CONTRADICTS",
            reliability_tier="primary_source",
        ),
        EvidenceItem(
            source_name="Source C",
            source_url="https://example.org/c",
            published_date="Encyclopedic Reference",
            snippet="Blood sugar is regulated by insulin in the human body.",
            stance="CONTEXT",
            reliability_tier="established_press",
        ),
    ]
    with patch("app.services.fact_checker.search_independent_evidence", new_callable=AsyncMock, return_value=mixed):
        report = asyncio.run(
            analyze_article(
                url="https://user-selection.credlearn",
                title="Supplement Claim",
                content="The supplement lowers blood sugar levels in adults.",
                selected_text="The supplement lowers blood sugar levels in adults.",
            )
        )
        c = report.claims[0]
        assert c.classification == "Partially supported", c.classification
        assert len(c.supporting_evidence) == 1
        assert len(c.contradicting_evidence) == 1
        assert len(c.contextual_evidence) == 1


if __name__ == "__main__":
    test_contextual_vs_contradicting_nli()
    test_contextual_sources_separated_in_fact_checker()
    test_contextual_only_never_forces_supported_or_contradicted()
    test_conflicting_sources_yield_mixed_evidence()
    print("All 4 evidence classification & false-contradiction tests passed!")
