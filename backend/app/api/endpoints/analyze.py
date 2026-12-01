"""
TruthGuard AI - API Endpoints
"""
import logging
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from app.models.schemas import (
    AnalyzeRequest,
    AnalyzeClaimRequest,
    TruthGuardReport,
    ClaimAnalysis,
    GeminiContextRequest,
    GeminiAskRequest,
)
from app.services.fact_checker import analyze_article
from app.services.input_analyzer import analyze_user_input
from app.data.demos import DEMO_ARTICLES, get_demo_list
from app.services.search_service import search_independent_evidence, search_kb_evidence
from app.services.gemini_service import (
    explain_verification_with_gemini,
    ask_credlearn_with_gemini,
    simplify_topic_with_gemini,
    generate_quiz_with_gemini,
)
from app.config import settings

logger = logging.getLogger("truthguard.api")
router = APIRouter()


class VerifyClaimRequest(BaseModel):
    claim: str
    evidence: Optional[str] = None   # optional — KB will search if omitted
    top_k: int = 3

@router.post("/analyze", response_model=TruthGuardReport)
async def analyze_webpage(request: AnalyzeRequest):
    """
    Analyze article title, author, publication date, content, and source URL.
    Identifies claims, retrieves independent evidence, analyzes headline and source transparency.
    """
    try:
        if not request.title and not request.content:
            raise HTTPException(status_code=400, detail="Either title or content must be provided.")

        report = await analyze_article(
            url=request.url,
            title=request.title or "Untitled Webpage",
            content=request.content or request.title or "",
            author=request.author,
            published_date=request.published_date,
            selected_text=request.selected_text
        )
        return report
    except HTTPException:
        raise
    except Exception:
        logger.exception("Error analyzing article")
        raise HTTPException(status_code=500, detail="Article analysis failed due to an internal error.")

@router.post("/analyze-claim")
async def analyze_single_claim(request: AnalyzeClaimRequest):
    """
    Analyze a single selected text fragment or user claim against independent evidence.
    """
    try:
        report = await analyze_article(
            url=request.context_url or "https://user-selection.truthguard",
            title=request.article_title or f"Selection: {request.claim_text[:50]}...",
            content=request.claim_text,
            selected_text=request.claim_text
        )
        return report
    except HTTPException:
        raise
    except Exception:
        logger.exception("Error analyzing claim")
        raise HTTPException(status_code=500, detail="Claim analysis failed due to an internal error.")

@router.get("/demos")
async def list_demos():
    """
    List available demonstration scenarios with pre-configured verified facts.
    """
    return {
        "status": "success",
        "demos": get_demo_list()
    }

@router.get("/demos/{demo_id}")
async def get_demo_item(demo_id: str):
    """
    Retrieve specific demo article data and run analysis.
    """
    if demo_id not in DEMO_ARTICLES:
        raise HTTPException(status_code=404, detail="Demo scenario not found.")
    
    demo_data = DEMO_ARTICLES[demo_id]
    report = await analyze_article(
        url=demo_data["url"],
        title=demo_data["title"],
        content=demo_data["content"],
        author=demo_data["author"],
        published_date=demo_data["published_date"]
    )
    return {
        "article": demo_data,
        "report": report
    }


@router.post("/verify-claim")
async def verify_claim_endpoint(request: VerifyClaimRequest):
    """
    POST /api/verify-claim
    Verify a single claim using the hybrid knowledge base + NLI model pipeline.

    Request body:
      { "claim": "...", "evidence": "..." (optional), "top_k": 3 }

    Returns structured JSON with verdict, confidence, KB evidence used, and explanation.
    """
    claim = (request.claim or "").strip()
    if not claim:
        raise HTTPException(status_code=400, detail="claim field is required and must not be empty.")

    # Mandatory validation gate BEFORE evidence retrieval or DeBERTa NLI
    input_res = analyze_user_input(claim, is_full_article=False)
    if not input_res.should_verify:
        status_code_label = (
            "INCOMPLETE_CLAIM" if input_res.input_type in ("INCOMPLETE", "TOPIC_KEYWORD")
            else "NEEDS_CLARIFICATION" if input_res.input_type in ("AMBIGUOUS", "COMMAND", "GREETING", "HYPOTHETICAL")
            else "QUESTION" if input_res.input_type == "QUESTION"
            else "OPINION" if input_res.input_type == "OPINION"
            else "NOT_ENOUGH_INFO"
        )
        return {
            "claim": claim,
            "verdict": status_code_label,
            "student_status": input_res.user_status,
            "input_type": input_res.input_type,
            "confidence": 0.0,
            "explanation": input_res.message,
            "nli_scores": {},
            "nli_model": "skipped_validation_gate",
            "nli_available": False,
            "evidence_used": None,
            "kb_evidence": [],
            "supporting_evidence": [],
            "contradicting_evidence": [],
            "kb_available": False,
        }

    # 1. Get user-supplied evidence OR retrieve from KB
    user_evidence = (request.evidence or "").strip() or None
    kb_evidence_items = []

    if not user_evidence:
        try:
            kb_evidence_items = await search_kb_evidence(claim, top_k=request.top_k)
        except Exception as exc:
            logger.debug(f"KB search error: {exc}")

    # Choose best evidence for NLI (prefer user-supplied)
    nli_evidence = user_evidence
    if not nli_evidence and kb_evidence_items:
        # Combine top KB snippets
        nli_evidence = " ".join(
            item.snippet for item in kb_evidence_items[:2] if item.snippet
        )

    # 2. Run NLI verifier
    nli_result = {"verdict": "NOT_ENOUGH_INFO", "confidence": 0.0, "scores": {}, "model": "N/A"}
    nli_available = False
    try:
        sys.path.insert(0, str(Path(__file__).parents[3]))
        from models.nli_verifier import verify as nli_verify
        nli_result = nli_verify(claim, nli_evidence)
        nli_available = True
    except Exception as exc:
        logger.warning(f"NLI verifier unavailable: {exc}")

    # 3. Format response
    verdict   = nli_result.get("verdict", "NOT_ENOUGH_INFO")
    confidence = nli_result.get("confidence", 0.0)

    # Explanation
    if verdict == "SUPPORTED":
        explanation = "The retrieved evidence supports this claim."
    elif verdict == "REFUTED":
        explanation = "The retrieved evidence contradicts this claim."
    else:
        explanation = (
            "Insufficient evidence to verify or refute this claim. "
            "No reliable evidence with sufficient confidence was found."
        )

    return {
        "claim":     claim,
        "verdict":   verdict,
        "confidence": confidence,
        "explanation": explanation,
        "nli_scores": nli_result.get("scores", {}),
        "nli_model":  nli_result.get("model", "N/A"),
        "nli_available": nli_available,
        "evidence_used": user_evidence,
        "kb_evidence": [
            {
                "source_name":    item.source_name,
                "source_url":     item.source_url,
                "snippet":        item.snippet,
                "stance":         item.stance,
                "reliability_tier": item.reliability_tier,
            }
            for item in kb_evidence_items
        ],
        "supporting_evidence":    [e for e in kb_evidence_items if e.stance == "SUPPORTS"],
        "contradicting_evidence": [e for e in kb_evidence_items if e.stance == "CONTRADICTS"],
        "kb_available": len(kb_evidence_items) > 0,
    }


@router.post("/gemini/explain")
async def gemini_explain_endpoint(request: GeminiContextRequest):
    """Feature A: Student-friendly Gemini explanation of a DeBERTa-verified claim."""
    ev_dicts = [e.model_dump() for e in request.evidence]
    logger.info(f"[Gemini] explain requested | verdict={request.verdict} | evidence={len(ev_dicts)}")
    res = await explain_verification_with_gemini(
        claim=request.claim.strip(),
        verdict=request.verdict,
        confidence=str(request.confidence),
        evidence_items=ev_dicts,
    )
    if not res.get("ok"):
        logger.warning(f"[Gemini] explain failed: {res.get('error_code')} - {res.get('error')}")
    return res


@router.post("/gemini/ask")
async def gemini_ask_endpoint(request: GeminiAskRequest):
    """Feature B: Ask CredLearn interactive follow-up Q&A grounded in retrieved evidence."""
    ev_dicts = [e.model_dump() for e in request.evidence]
    logger.info(f"[Gemini] ask requested | verdict={request.verdict} | evidence={len(ev_dicts)}")
    res = await ask_credlearn_with_gemini(
        claim=request.claim.strip(),
        verdict=request.verdict,
        evidence_items=ev_dicts,
        question=request.question.strip(),
        history=request.history,
    )
    if not res.get("ok"):
        logger.warning(f"[Gemini] ask failed: {res.get('error_code')} - {res.get('error')}")
    return res


@router.post("/gemini/simplify")
async def gemini_simplify_endpoint(request: GeminiContextRequest):
    """Feature C: Explain the verified topic in beginner-friendly language."""
    ev_dicts = [e.model_dump() for e in request.evidence]
    logger.info(f"[Gemini] simplify requested | verdict={request.verdict} | evidence={len(ev_dicts)}")
    res = await simplify_topic_with_gemini(
        claim=request.claim.strip(),
        verdict=request.verdict,
        evidence_items=ev_dicts,
    )
    if not res.get("ok"):
        logger.warning(f"[Gemini] simplify failed: {res.get('error_code')} - {res.get('error')}")
    return res


@router.post("/gemini/quiz")
async def gemini_quiz_endpoint(request: GeminiContextRequest):
    """Feature D: Generate 3 evidence-grounded multiple-choice quiz questions."""
    ev_dicts = [e.model_dump() for e in request.evidence]
    logger.info(f"[Gemini] quiz requested | verdict={request.verdict} | evidence={len(ev_dicts)}")
    res = await generate_quiz_with_gemini(
        claim=request.claim.strip(),
        verdict=request.verdict,
        evidence_items=ev_dicts,
    )
    if not res.get("ok"):
        logger.warning(f"[Gemini] quiz failed: {res.get('error_code')} - {res.get('error')}")
    return res
