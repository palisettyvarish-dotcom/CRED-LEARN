"""
CredLearn AI - Gemini LLM Integration
Provides student-friendly explanations, follow-up Q&A (Ask CredLearn),
topic simplification, and 3-question quizzes strictly grounded in
the backend's retrieved evidence and DeBERTa's primary verdict.

IMPORTANT:
- DeBERTa remains the primary verification engine.
- Gemini NEVER changes the verification verdict or invents sources/citations.
"""
import asyncio
import json
import logging
import os
from typing import Optional, Dict, Any, List
from app.config import settings

logger = logging.getLogger("truthguard.gemini")

STRICT_GROUNDING_RULES = """STRICT RULES:
1. You are CredLearn AI, a warm, clear educational assistant helping students understand topics they read online.
2. Internally, the verification result for this claim is: {verdict}. NEVER override or contradict this conclusion.
3. Base your answer ONLY on the retrieved evidence provided below.
4. NEVER invent sources, URLs, statistics, study names, or quotations.
5. NEVER mention internal machine-learning terms such as "DeBERTa", "NLI", "entailment", "contradiction", "NEI", "SUPPORTED", "REFUTED", "NOT_ENOUGH_INFO", "confidence score", or "retrieved passages". Write naturally for students!
6. If the internal result is NOT_ENOUGH_INFO or evidence is limited/conflicting, explain honestly in plain English (for example: "There isn't enough reliable information here to confirm this yet.").
7. Keep paragraphs short, clear, and easy to scan."""


def _get_api_key(api_key_override: Optional[str] = None) -> str:
    return (
        (api_key_override or "").strip()
        or (settings.GEMINI_API_KEY or "").strip()
        or os.environ.get("GEMINI_API_KEY", "").strip()
    )


def _format_evidence_block(evidence_items: List[Dict[str, Any]]) -> str:
    if not evidence_items:
        return "No independent evidence snippets were retrieved for this claim."
    lines = []
    for i, ev in enumerate(evidence_items[:8], 1):
        src = ev.get("source_name") or "Unknown Source"
        url = ev.get("source_url") or "No URL"
        stance = ev.get("stance") or "CONTEXT"
        snippet = (ev.get("snippet") or "").strip()[:400]
        lines.append(f"[{i}] {src} ({stance}) | URL: {url}\n    Snippet: \"{snippet}\"")
    return "\n".join(lines)


async def _call_gemini(
    prompt: str,
    *,
    json_mode: bool = False,
    api_key_override: Optional[str] = None,
    max_output_tokens: int = 700,
) -> Dict[str, Any]:
    """
    Call Google Gen AI SDK safely with timeout, missing-key, and rate-limit handling.
    Never exposes or logs the API key.
    """
    api_key = _get_api_key(api_key_override)
    if not api_key:
        return {
            "ok": False,
            "error": (
                "GEMINI_API_KEY is missing. Add your key to backend/.env "
                "to enable Gemini AI explanations, Ask CredLearn, Simplify, and Quiz."
            ),
            "error_code": "MISSING_API_KEY",
        }

    try:
        from google import genai
    except ImportError:
        return {
            "ok": False,
            "error": "google-genai SDK is not installed in the Python environment.",
            "error_code": "SDK_MISSING",
        }

    def _sync_generate() -> str:
        client = genai.Client(api_key=api_key, http_options={"timeout": 15000})
        config: Dict[str, Any] = {
            "temperature": 0.3,
            "max_output_tokens": max_output_tokens,
        }
        if json_mode:
            config["response_mime_type"] = "application/json"

        model_name = (settings.GEMINI_MODEL or "gemini-3.5-flash-lite").strip()
        # Try configured verified model first, then verified fallback models on transient/model errors
        candidates: List[str] = []
        for m in (model_name, "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash"):
            if m and m not in candidates:
                candidates.append(m)

        last_exc: Optional[Exception] = None
        for idx, m_name in enumerate(candidates):
            req_cfg = dict(config)
            if "lite" not in m_name:
                req_cfg["thinking_config"] = {"thinking_budget": 0}
            try:
                resp = client.models.generate_content(
                    model=m_name,
                    contents=prompt,
                    config=req_cfg,
                )
                return (resp.text or "").strip()
            except Exception as exc:
                last_exc = exc
                err_lower = str(exc).lower()
                if "thinking" in err_lower and "thinking_config" in req_cfg:
                    try:
                        req_cfg.pop("thinking_config", None)
                        resp = client.models.generate_content(
                            model=m_name,
                            contents=prompt,
                            config=req_cfg,
                        )
                        return (resp.text or "").strip()
                    except Exception as exc2:
                        last_exc = exc2
                        err_lower = str(exc2).lower()
                is_failover = any(
                    k in err_lower
                    for k in (
                        "503", "504", "unavailable", "gateway timeout", "high demand",
                        "remoteprotocol", "reset", "timeout", "timed out",
                        "not found", "404", "no longer available", "429", "resource_exhausted",
                    )
                )
                if is_failover and idx < len(candidates) - 1:
                    import time
                    time.sleep(0.3)
                    continue
                raise last_exc
        if last_exc:
            raise last_exc
        return ""

    try:
        text = await asyncio.wait_for(asyncio.to_thread(_sync_generate), timeout=35.0)
        if not text:
            return {
                "ok": False,
                "error": "Gemini returned an empty response. Your fact-check result is still available.",
                "error_code": "EMPTY_RESPONSE",
            }
        return {"ok": True, "text": text}
    except asyncio.TimeoutError:
        logger.warning("Gemini API request timed out.")
        return {
            "ok": False,
            "error": "Gemini took too long to respond. Your fact-check result is still available.",
            "error_code": "TIMEOUT",
        }
    except Exception as exc:
        err_str = str(exc)
        err_lower = err_str.lower()
        logger.warning(f"Gemini API error: {type(exc).__name__}")
        if "429" in err_str or "quota" in err_lower or "rate" in err_lower or "resource_exhausted" in err_lower:
            return {
                "ok": False,
                "error": "Gemini API quota exceeded. Your fact-check result is still available—please try again shortly.",
                "error_code": "RATE_LIMIT",
            }
        if "api key" in err_lower or "api_key" in err_lower or "401" in err_str or "403" in err_str or "permission_denied" in err_lower:
            return {
                "ok": False,
                "error": "Gemini API key is invalid or unauthorized. Please check backend/.env.",
                "error_code": "INVALID_API_KEY",
            }
        if "404" in err_str or "not found" in err_lower or "no longer available" in err_lower:
            return {
                "ok": False,
                "error": "Selected Gemini model is unavailable. Your fact-check result is still available.",
                "error_code": "MODEL_UNAVAILABLE",
            }
        if "504" in err_str or "timeout" in err_lower or "timed out" in err_lower:
            return {
                "ok": False,
                "error": "Gemini took too long to respond. Your fact-check result is still available.",
                "error_code": "TIMEOUT",
            }
        if "connect" in err_lower or "network" in err_lower or "503" in err_str or "unavailable" in err_lower:
            return {
                "ok": False,
                "error": "Gemini is temporarily unavailable. Your fact-check result is still available.",
                "error_code": "NETWORK_ERROR",
            }
        return {
            "ok": False,
            "error": "Gemini is temporarily unavailable. Your fact-check result is still available.",
            "error_code": "API_ERROR",
        }


async def explain_verification_with_gemini(
    claim: str,
    verdict: str,
    confidence: str,
    evidence_items: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Feature A: Generate a clean, student-friendly explanation without technical ML jargon.
    """
    ev_block = _format_evidence_block(evidence_items)
    prompt = f"""{STRICT_GROUNDING_RULES.format(verdict=verdict)}

CLAIM: "{claim}"

RETRIEVED EVIDENCE:
{ev_block}

Write a clear, natural explanation for a student (under 140 words) using this exact structure:
Here's what the evidence shows:
<1-2 short, clear paragraphs explaining what is accurate, what is inaccurate, or what important context is needed, using only the retrieved evidence.>

In short: <One crisp, memorable takeaway sentence.>"""

    res = await _call_gemini(prompt, max_output_tokens=450)
    if not res["ok"]:
        return res
    return {"ok": True, "explanation": res["text"], "verdict": verdict}


async def ask_credlearn_with_gemini(
    claim: str,
    verdict: str,
    evidence_items: List[Dict[str, Any]],
    question: str,
    history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """
    Feature B: Answer a student's follow-up question strictly using the claim,
    retrieved evidence, and previous conversation context.
    """
    ev_block = _format_evidence_block(evidence_items)
    history_lines: List[str] = []
    for turn in (history or [])[-6:]:
        role = "Student" if turn.get("role") == "user" else "CredLearn"
        txt = (turn.get("text") or "").strip()[:350]
        if txt:
            history_lines.append(f"{role}: {txt}")
    history_block = "\n".join(history_lines) if history_lines else "None"

    prompt = f"""{STRICT_GROUNDING_RULES.format(verdict=verdict)}

ORIGINAL CLAIM: "{claim}"

RETRIEVED EVIDENCE:
{ev_block}

PREVIOUS CONVERSATION:
{history_block}

STUDENT QUESTION: "{question}"

Give a direct, helpful answer in simple English (under 150 words) using ONLY the claim, retrieved evidence, and conversation context above. Do not mention technical verification labels or confidence scores."""

    res = await _call_gemini(prompt, max_output_tokens=500)
    if not res["ok"]:
        return res
    return {"ok": True, "answer": res["text"], "verdict": verdict}


async def simplify_topic_with_gemini(
    claim: str,
    verdict: str,
    evidence_items: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Feature C: Explain the verified topic in beginner-friendly language with analogies.
    """
    ev_block = _format_evidence_block(evidence_items)
    prompt = f"""{STRICT_GROUNDING_RULES.format(verdict=verdict)}

CLAIM: "{claim}"

RETRIEVED EVIDENCE:
{ev_block}

Explain this topic in beginner-friendly language (as if explaining to a student learning it for the first time, under 150 words). Use a simple everyday analogy or example if helpful. Keep every fact strictly consistent with the retrieved evidence and avoid technical jargon."""

    res = await _call_gemini(prompt, max_output_tokens=450)
    if not res["ok"]:
        return res
    return {"ok": True, "simplified_explanation": res["text"], "verdict": verdict}


async def generate_quiz_with_gemini(
    claim: str,
    verdict: str,
    evidence_items: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Feature D: Generate 3-4 multiple-choice questions based on the verified topic
    and available evidence. Never generates unsupported facts.
    """
    ev_block = _format_evidence_block(evidence_items)
    prompt = f"""{STRICT_GROUNDING_RULES.format(verdict=verdict)}

CLAIM: "{claim}"

RETRIEVED EVIDENCE:
{ev_block}

Generate 3 to 4 multiple-choice questions to test a student's understanding of this topic and the retrieved facts.
Do NOT invent unsupported facts, and do NOT mention technical ML terms like DeBERTa, NLI, or internal verdicts.

Return ONLY valid JSON with this exact schema:
{{
  "questions": [
    {{
      "question": "...",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_index": 0,
      "explanation": "Short plain-English explanation grounded in the evidence"
    }}
  ]
}}"""

    res = await _call_gemini(prompt, json_mode=True, max_output_tokens=900)
    if not res["ok"]:
        return res

    try:
        parsed = json.loads(res["text"])
        questions = parsed.get("questions", [])[:5]
        valid_questions = []
        for q in questions:
            opts = q.get("options", [])
            idx = int(q.get("correct_index", 0))
            if q.get("question") and isinstance(opts, list) and len(opts) >= 2:
                valid_questions.append({
                    "question": str(q["question"]),
                    "options": [str(o) for o in opts[:4]],
                    "correct_index": max(0, min(idx, len(opts[:4]) - 1)),
                    "explanation": str(q.get("explanation", "")),
                })
        if not valid_questions:
            return {
                "ok": False,
                "error": "Could not generate valid quiz questions from the available evidence.",
                "error_code": "INVALID_QUIZ_FORMAT",
            }
        return {"ok": True, "questions": valid_questions, "verdict": verdict}
    except Exception as exc:
        logger.warning(f"Quiz JSON parse error: {exc}")
        return {
            "ok": False,
            "error": "Gemini returned an unexpected quiz format. Please try again.",
            "error_code": "PARSE_ERROR",
        }


# Kept for backward compatibility with any external callers
async def analyze_with_gemini(
    url: str,
    title: str,
    content: str,
    author: Optional[str] = None,
    published_date: Optional[str] = None,
    api_key_override: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    return None
