"""
TruthGuard AI - Master Fact-Checking & Synthesis Engine
Orchestrates claim breakdown, independent evidence search, headline checking,
source transparency audit, and synthesis.
"""
from datetime import datetime, timezone
import logging
from typing import Optional, List
from app.models.schemas import (
    TruthGuardReport,
    ClaimAnalysis,
    ClaimClassification,
    ArticleSummary,
    HeadlineAnalysis,
    SourceTransparency,
    EvidenceItem
)
from app.services.search_service import search_independent_evidence
from app.services.claim_extractor import (
    analyze_headline,
    extract_claims_heuristic,
    extract_claims_from_selection,
)
from app.services.input_analyzer import analyze_user_input, detect_claim_type
from app.services.evidence_validator import evaluate_math_claim
from app.services.credibility import analyze_source_transparency, clean_domain
from app.services.gemini_service import explain_verification_with_gemini
from app.config import settings
from app.data.demos import DEMO_ARTICLES

logger = logging.getLogger("truthguard.checker")


def _classify_live_evidence_with_nli(claim_str: str, evidence_list: List[EvidenceItem]) -> None:
    """
    Classify retrieved evidence passages into one of 4 distinct categories:
      - SUPPORTS (Supporting)
      - CONTRADICTS (Contradicting)
      - CONTEXT (Topically relevant background, neither establishes nor contradicts)
      - NEUTRAL (Insufficient / Irrelevant)
    Mutates stance in-place. Neutral/irrelevant items are kept out of SUPPORTS/CONTRADICTS.
    """
    live_context = [
        e for e in evidence_list
        if e.stance in ("CONTEXT", "NEUTRAL")
        and e.reliability_tier != "fact_checking_dataset"
        and (
            e.published_date in ("Live Web Source", "Encyclopedic Reference")
            or (e.divergence_notes is not None and "Tavily" in e.divergence_notes)
        )
    ]
    if not live_context:
        return

    try:
        from models.nli_verifier import verify as nli_verify
    except Exception:
        return

    for ev in live_context:
        try:
            res = nli_verify(claim_str, ev.snippet, threshold=0.62)
            verdict = res.get("verdict")
            conf = res.get("confidence", 0.0)
            reason = res.get("reason", "")
            if reason in ("no_topical_overlap", "sports_format_mismatch", "different_biographical_subject"):
                ev.stance = "NEUTRAL"
            elif verdict == "SUPPORTED" and conf >= 0.62:
                ev.stance = "SUPPORTS"
            elif verdict == "REFUTED" and (
                conf >= 0.88 or reason in ("competing_entity_conflict", "numerical_constraint_contradicted")
            ):
                ev.stance = "CONTRADICTS"
            else:
                ev.stance = "CONTEXT"
        except Exception as exc:
            logger.debug(f"NLI live classification skipped: {exc}")
            break

    # Multi-passage corroboration: if no single passage entailed the claim,
    # test the top 2 contextual passages combined (handles multi-clause historical/event claims).
    if not any(e.stance == "SUPPORTS" for e in evidence_list):
        ctx_items = [e for e in live_context if e.stance == "CONTEXT"]
        if len(ctx_items) >= 2:
            combined_snippet = f"{ctx_items[0].snippet} {ctx_items[1].snippet}"[:1400]
            try:
                res = nli_verify(claim_str, combined_snippet, threshold=0.62)
                if res.get("verdict") == "SUPPORTED" and res.get("confidence", 0.0) >= 0.62:
                    ctx_items[0].stance = "SUPPORTS"
            except Exception:
                pass

async def analyze_article(
    url: str,
    title: str,
    content: str,
    author: Optional[str] = None,
    published_date: Optional[str] = None,
    selected_text: Optional[str] = None
) -> TruthGuardReport:
    """
    Main orchestration function to analyze an article or selected passage.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    domain = clean_domain(url)

    # 1. Check if this matches a curated demonstration scenario
    matched_demo_key = None
    for k, v in DEMO_ARTICLES.items():
        if v["url"] in url or v["title"].lower() in title.lower() or (url and k in url):
            matched_demo_key = k
            break

    # 2. Primary Verification Engine (Input Understanding -> Retrieval -> DeBERTa NLI)
    logger.info(
        f"[Pipeline] Stage A Article Extraction | url={url} | title={title[:60]!r} | content_chars={len(content or '')}"
    )
    context_conditions: List[str] = []
    if selected_text and len(selected_text.strip()) > 0:
        input_res = analyze_user_input(selected_text, is_full_article=False)
        if not input_res.should_verify:
            # Non-verifiable input (incomplete, topic, question, opinion, prediction, hypothetical, greeting)
            headline_obj = analyze_headline(title, content)
            transparency = analyze_source_transparency(
                url=url, content=content, author=author, published_date=published_date, claim_corroboration_ratio=0.0
            )
            non_verifiable_claim = ClaimAnalysis(
                claim_id="c1",
                claim_text=selected_text.strip(),
                category="general",
                classification="Unverified / insufficient evidence",
                student_status=input_res.user_status,
                input_type=input_res.input_type,
                deberta_verdict="NOT_ENOUGH_INFO",
                explanation=input_res.message,
                confidence="low",
                supporting_evidence=[],
                contradicting_evidence=[],
                missing_context=None,
            )
            summary_obj = ArticleSummary(
                tldr=input_res.message,
                main_factual_claims=[selected_text.strip()],
                important_missing_context=[],
                verified_elements=[],
                uncertain_or_disputed=[selected_text.strip()],
            )
            return TruthGuardReport(
                article_title=title,
                source_url=url,
                domain=domain,
                author=author,
                published_date=published_date,
                overall_evidence_assessment="Unverified / Insufficient Evidence",
                assessment_summary=input_res.message,
                has_warning=False,
                warning_reason=None,
                warning_affected_claims=[],
                claims=[non_verifiable_claim],
                headline_analysis=headline_obj,
                source_transparency=transparency,
                summary=summary_obj,
                is_demo_mode=False,
                engine="CredLearn Verification Engine",
                analyzed_at=now_iso,
            )
        extracted_claim_strings = input_res.extracted_claims
        context_conditions = input_res.requires_context_conditions
    else:
        extracted_claim_strings = extract_claims_heuristic(content, title)

    logger.info(
        f"[Pipeline] Stage B Claim Extraction | count={len(extracted_claim_strings)} | ids={[f'c{i}' for i in range(1, len(extracted_claim_strings)+1)]}"
    )

    analyzed_claims: List[ClaimAnalysis] = []
    has_contradicted = False
    has_misleading_context = False
    has_supported = False
    warning_claims: List[str] = []

    for idx, claim_str in enumerate(extracted_claim_strings, 1):
        claim_id = f"c{idx}"
        detected_claim_type = detect_claim_type(claim_str)
        math_res = evaluate_math_claim(claim_str) if detected_claim_type == "mathematical_expression" else None
        if math_res is not None:
            evidence_list = [
                EvidenceItem(
                    source_name="Mathematical Evaluation Engine",
                    source_url="https://en.wikipedia.org/wiki/Arithmetic",
                    published_date="Deterministic Calculation",
                    snippet=str(math_res["explanation"]),
                    stance="SUPPORTS" if math_res["supported"] else "CONTRADICTS",
                    reliability_tier="primary_source",
                    divergence_notes="Verified via deterministic arithmetic AST evaluation.",
                )
            ]
        else:
            evidence_list = await search_independent_evidence(claim_str, domain_context=domain)
            _classify_live_evidence_with_nli(claim_str, evidence_list)

        supporting_ev = [e for e in evidence_list if e.stance == "SUPPORTS"]
        contradicting_ev = [e for e in evidence_list if e.stance == "CONTRADICTS"]
        context_ev = [e for e in evidence_list if e.stance == "CONTEXT"]

        classification: ClaimClassification
        explanation: str
        confidence = "medium"
        missing_ctx = None

        # Check conflicting evidence FIRST before pure contradiction/support
        if supporting_ev and contradicting_ev:
            classification = "Partially supported"
            explanation = (
                f"Independent sources present conflicting conclusions: {supporting_ev[0].source_name} "
                f"supports aspects of this claim, while {contradicting_ev[0].source_name} contradicts it."
            )
            confidence = "medium"
            has_supported = True
            has_misleading_context = True

        elif contradicting_ev:
            classification = "Contradicted by evidence"
            explanation = (
                f"Contradicted by documented consensus from {contradicting_ev[0].source_name}. "
                f"{contradicting_ev[0].snippet}"
            )
            confidence = "high"
            has_contradicted = True
            warning_claims.append(claim_str)

        elif supporting_ev:
            classification = "Supported by evidence"
            explanation = (
                f"Directly corroborated by published research/reporting from {supporting_ev[0].source_name}."
            )
            confidence = "high"
            has_supported = True

        elif context_ev and any(
            e.reliability_tier in ("primary_source", "fact_checker", "established_press")
            and e.published_date not in ("Encyclopedic Reference", "Live Web Source")
            for e in context_ev
        ):
            # Curated authoritative context warning (omitted qualifiers)
            classification = "Misleading or missing context"
            explanation = (
                f"While referencing real concepts, critical qualifying context is omitted according to {context_ev[0].source_name}."
            )
            missing_ctx = context_ev[0].divergence_notes or "Context needed regarding scale, duration, or qualifiers."
            has_misleading_context = True
            warning_claims.append(claim_str)

        else:
            # IMPORTANT: Contextual background alone does NOT establish or contradict a claim.
            classification = "Unverified / insufficient evidence"
            explanation = (
                "Retrieved sources provide related background context, but do not directly confirm or contradict this exact claim."
                if context_ev
                else "Insufficient independent primary sources or official registry data found to definitively verify or refute this claim at this time."
            )
            confidence = "low"

        # Determine category
        cat = "general"
        lower_c = claim_str.lower()
        if any(w in lower_c for w in ["cure", "diabetes", "drug", "fda", "doctor", "health", "vitamin"]):
            cat = "health"
        elif any(w in lower_c for w in ["telescope", "space", "planet", "nasa", "astronomy", "physics"]):
            cat = "science"
        elif any(w in lower_c for w in ["inflation", "cpi", "economy", "fed", "prices", "market"]):
            cat = "economy"
        elif any(w in lower_c for w in ["bunker", "airport", "secret", "conspiracy", "covert"]):
            cat = "investigation"

        deberta_verdict = (
            "SUPPORTED" if classification == "Supported by evidence"
            else "REFUTED" if classification == "Contradicted by evidence"
            else "NOT_ENOUGH_INFO"
        )
        normalized_verdict = (
            "SUPPORTED" if classification == "Supported by evidence"
            else "REFUTED" if classification == "Contradicted by evidence"
            else "CONFLICTING" if classification == "Partially supported"
            else "UNVERIFIED"
        )

        gemini_expl = None
        if idx == 1 and (settings.GEMINI_API_KEY or "").strip():
            ev_dicts = [e.model_dump() for e in evidence_list]
            g_res = await explain_verification_with_gemini(
                claim=claim_str,
                verdict=deberta_verdict,
                confidence=confidence,
                evidence_items=ev_dicts,
            )
            if g_res.get("ok"):
                gemini_expl = g_res.get("explanation")

        if idx == 1 and context_conditions and not missing_ctx:
            missing_ctx = " ".join(context_conditions)

        analyzed_claims.append(ClaimAnalysis(
            claim_id=claim_id,
            claim_text=claim_str,
            category=cat,
            classification=classification,
            student_status=(
                "Supported" if classification == "Supported by evidence"
                else "Contradicted" if classification == "Contradicted by evidence"
                else "Mixed Evidence" if classification in ("Partially supported", "Misleading or missing context")
                else "Insufficient Evidence"
            ),
            input_type="COMPLETE_CLAIM",
            deberta_verdict=deberta_verdict,
            verdict=normalized_verdict,
            claim_type=detected_claim_type,
            explanation=explanation,
            gemini_explanation=gemini_expl,
            confidence=confidence,
            supporting_evidence=supporting_ev,
            contradicting_evidence=contradicting_ev,
            contextual_evidence=context_ev,
            missing_context=missing_ctx
        ))

    # Headline analysis
    headline_obj = analyze_headline(title, content)

    # Source transparency
    corroboration_ratio = 1.0 if has_supported and not has_contradicted else (0.5 if has_supported else 0.1)
    transparency = analyze_source_transparency(
        url=url,
        content=content,
        author=author,
        published_date=published_date,
        claim_corroboration_ratio=corroboration_ratio
    )

    # Overall Evidence Assessment (Categorical, NO deceptive single truth score!)
    supported_count = sum(1 for c in analyzed_claims if c.classification == "Supported by evidence")
    contradicted_count = sum(1 for c in analyzed_claims if c.classification == "Contradicted by evidence")
    if has_contradicted and (contradicted_count > supported_count or supported_count == 0):
        overall_assessment = "Significant Misinformation Detected"
        assessment_summary = (
            "Independent primary sources and fact-checking registries directly contradict core assertions in this piece. "
            "Claims make absolute assertions not substantiated by empirical evidence."
        )
        has_warning = True
        warning_reason = (
            "Potentially misleading or contradicted claims were identified. Review the detailed claim breakdown below before relying on this information."
        )
    elif has_contradicted or headline_obj.is_misleading or has_misleading_context:
        overall_assessment = "Partially Supported with Context Needed"
        assessment_summary = (
            "The content or headline contains elements of truth but includes disputed assertions, lacks crucial qualifying context, or exaggerates the findings."
        )
        has_warning = True
        warning_reason = (
            "Some claims are disputed or missing important qualifying context. Review the detailed claim breakdown below."
        )
    elif has_supported and not has_contradicted:
        overall_assessment = "Strong Evidence Support"
        assessment_summary = (
            "Primary claims in this article are corroborated by established independent reporting, official records, or scientific publications."
        )
        has_warning = False
        warning_reason = None
    else:
        overall_assessment = "Unverified / Insufficient Evidence"
        assessment_summary = (
            "The claims could neither be firmly confirmed nor disproved through accessible credible sources. Exercise appropriate caution."
        )
        has_warning = False
        warning_reason = None

    # Summary synthesis
    verified_items = [c.claim_text for c in analyzed_claims if c.classification == "Supported by evidence"]
    uncertain_items = [c.claim_text for c in analyzed_claims if c.classification in ["Contradicted by evidence", "Unverified / insufficient evidence", "Misleading or missing context"]]
    missing_ctx_list = [c.missing_context for c in analyzed_claims if c.missing_context]
    if headline_obj.is_misleading and headline_obj.explanation not in missing_ctx_list:
        missing_ctx_list.append(headline_obj.explanation)

    summary_obj = ArticleSummary(
        tldr=(
            f"The article addresses '{title}'. Our analysis extracted {len(analyzed_claims)} key factual claims. "
            + (f"Headline stance is assessed as '{headline_obj.headline_vs_content_stance}'." if headline_obj.is_misleading else "The headline is generally aligned with the content.")
        ),
        main_factual_claims=[c.claim_text for c in analyzed_claims],
        important_missing_context=missing_ctx_list or ["No significant omitted context identified."],
        verified_elements=verified_items or ["None of the extracted claims were independently corroborated."],
        uncertain_or_disputed=uncertain_items or ["No claims were disputed by independent sources."]
    )

    is_demo = bool(matched_demo_key is not None or "sample" in url or not url.startswith("http"))

    return TruthGuardReport(
        article_title=title,
        source_url=url,
        domain=domain,
        author=author,
        published_date=published_date,
        overall_evidence_assessment=overall_assessment,
        assessment_summary=assessment_summary,
        has_warning=has_warning,
        warning_reason=warning_reason,
        warning_affected_claims=warning_claims,
        claims=analyzed_claims,
        headline_analysis=headline_obj,
        source_transparency=transparency,
        summary=summary_obj,
        is_demo_mode=is_demo,
        engine="TruthGuard Verification Engine (Demonstration & Heuristic Evidence Mode)" if is_demo else "TruthGuard Verification Engine",
        analyzed_at=now_iso
    )
