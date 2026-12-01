"""
CredLearn AI (TruthGuard) — NLI Claim Verifier
Uses a pretrained DeBERTa-based cross-encoder for Natural Language Inference.

Model: cross-encoder/nli-deberta-v3-small (with cached fallback to cross-encoder/nli-deberta-v3-base)
Input: (premise=evidence, hypothesis=canonical_claim) text pair
Output: verdict + confidence scores

Label mapping:
  entailment    -> SUPPORTED
  contradiction -> REFUTED
  neutral       -> NOT_ENOUGH_INFO
"""

import logging
import re
from typing import Optional
from app.services.evidence_validator import check_proposition_alignment, has_negation

logger = logging.getLogger("credlearn.nli")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
MODEL_NAME = "cross-encoder/nli-deberta-v3-small"
FALLBACK_DEBERTA_MODEL = "cross-encoder/nli-deberta-v3-base"
CONF_THRESH = 0.60   # below this -> NOT_ENOUGH_INFO regardless of top label
MAX_LEN = 512

LABEL_SUPPORTED = "SUPPORTED"
LABEL_REFUTED = "REFUTED"
LABEL_NEI = "NOT_ENOUGH_INFO"

HF_LABEL_MAP = {
    "contradiction": LABEL_REFUTED,
    "entailment": LABEL_SUPPORTED,
    "neutral": LABEL_NEI,
    "label_0": LABEL_REFUTED,
    "label_1": LABEL_SUPPORTED,
    "label_2": LABEL_NEI,
}

_SPACE_RE = re.compile(r"\s+")
_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200d\ufeff]")
_STOPWORDS = {
    "the", "and", "for", "are", "but", "not", "you", "all", "can", "had",
    "her", "was", "one", "our", "out", "has", "his", "how", "its", "may",
    "this", "that", "with", "from", "have", "they", "been", "were",
    "what", "when", "where", "which", "their", "there", "about", "into",
    "did", "does", "will", "would", "could", "should", "than", "then",
}


def _has_topical_overlap(claim_lower: str, evidence_text: str) -> bool:
    """
    Guard against NLI hallucinations on completely unrelated evidence snippets:
    require at least 1 shared content token (word >= 3 chars or digit) between claim and evidence.
    """
    c_tokens = {
        w for w in re.findall(r"[a-z0-9]+", claim_lower)
        if (len(w) >= 3 or w.isdigit()) and w not in _STOPWORDS
    }
    if not c_tokens:
        return True
    e_tokens = set(re.findall(r"[a-z0-9]+", evidence_text.lower()))
    return bool(c_tokens & e_tokens)

# ---------------------------------------------------------------------------
# Lazy singleton
# ---------------------------------------------------------------------------
_MODEL_CACHE: Optional[dict] = None


def _canonical_nli_claim(text: str) -> str:
    """
    Canonicalize claim text for deterministic NLI tokenization across casings
    and extra whitespace/punctuation, while preserving words, numbers, dates, and negations.
    """
    s = _CTRL_RE.sub(" ", text)
    s = _SPACE_RE.sub(" ", s).strip()
    s = re.sub(r"\s+([,.;:!?])", r"\1", s)
    s = re.sub(r"!{2,}", ".", s)
    s = re.sub(r"\?{2,}", "?", s)
    s = re.sub(r"\.{2,}", ".", s)
    if s.endswith("!") and not s.endswith("?!"):
        s = s[:-1] + "."
    return s.lower()


def _normalize_nli_evidence(text: str) -> str:
    s = _CTRL_RE.sub(" ", text)
    return _SPACE_RE.sub(" ", s).strip()


def _load_raw_model() -> dict:
    """Load tokenizer and sequence classification model once (singleton)."""
    global _MODEL_CACHE
    if _MODEL_CACHE is not None:
        return _MODEL_CACHE

    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    candidates = [
        (MODEL_NAME, True),
        (FALLBACK_DEBERTA_MODEL, True),
        (MODEL_NAME, False),
    ]
    last_exc: Optional[Exception] = None

    for name, local_only in candidates:
        try:
            logger.info(f"[NLI] Loading DeBERTa model ({name}, local_only={local_only})...")
            tokenizer = AutoTokenizer.from_pretrained(name, local_files_only=local_only)
            model_raw = AutoModelForSequenceClassification.from_pretrained(
                name, local_files_only=local_only
            )
            model_raw.eval()
            _MODEL_CACHE = {
                "tokenizer": tokenizer,
                "model_raw": model_raw,
                "model_name": name,
            }
            logger.info(f"[NLI] Loaded {name} successfully.")
            return _MODEL_CACHE
        except Exception as exc:
            last_exc = exc

    raise RuntimeError(f"Unable to load DeBERTa NLI model: {last_exc}")


# ---------------------------------------------------------------------------
# Core verification
# ---------------------------------------------------------------------------

def verify(
    claim: str,
    evidence: Optional[str],
    *,
    threshold: float = CONF_THRESH,
) -> dict:
    """
    Verify a claim against evidence using the DeBERTa NLI cross-encoder.
    Premise = evidence, Hypothesis = canonicalized claim.
    """
    if not evidence or not evidence.strip():
        return _nei_result(confidence=0.0, reason="no_evidence")

    if not claim or not claim.strip():
        return _nei_result(confidence=0.0, reason="no_claim")

    evidence_clean = _normalize_nli_evidence(evidence)[:1500]
    claim_clean = _canonical_nli_claim(claim)[:500]

    if not evidence_clean or not claim_clean:
        return _nei_result(confidence=0.0, reason="empty_after_normalization")

    alignment = check_proposition_alignment(claim_clean, evidence_clean)
    if not alignment["is_relevant"]:
        return _nei_result(confidence=0.0, reason=str(alignment["mismatch_reason"] or "irrelevant_evidence"))

    try:
        if alignment.get("sports_format_mismatch"):
            return _nei_result(confidence=0.0, reason="sports_format_mismatch")

        result = _verify_raw(claim_clean, evidence_clean, threshold)
        # Competing singular-role entity conflict or qualified superlative exception
        if alignment.get("mismatch_reason") == "superlative_exception_conflict":
            result["verdict"] = LABEL_REFUTED
            result["confidence"] = max(result["confidence"], 0.88)
            result["reason"] = "superlative_exception_conflict"
        elif alignment.get("competing_entity_conflict") and result["verdict"] == LABEL_SUPPORTED:
            result["verdict"] = LABEL_REFUTED
            result["reason"] = "competing_entity_conflict"
        # Numerical milestone / approximate satisfaction (e.g., 9,230 Test runs >= 2000 Test runs)
        elif (
            alignment.get("numerical_satisfied")
            and alignment.get("allow_supported")
            and alignment.get("overlap_ratio", 0.0) >= 0.30
            and has_negation(claim_clean) == has_negation(evidence_clean)
        ):
            result["verdict"] = LABEL_SUPPORTED
            result["confidence"] = max(result["confidence"], 0.88)
            result["reason"] = "numerical_constraint_satisfied"
        # Numerical milestone / bound contradiction (e.g., career total < claimed milestone)
        elif alignment.get("numerical_contradicted") and alignment.get("allow_contradicted", True):
            result["verdict"] = LABEL_REFUTED
            result["confidence"] = max(result["confidence"], 0.85)
            result["reason"] = "numerical_constraint_contradicted"
        # False-positive guard: never allow SUPPORTED when date, year, number, or entity coverage mismatches
        elif result["verdict"] == LABEL_SUPPORTED and not alignment["allow_supported"]:
            result["verdict"] = LABEL_NEI
            result["reason"] = str(alignment["mismatch_reason"] or "alignment_guard")
        # False-contradiction guard: never mark weak/background topic matches as CONTRADICTING
        elif result["verdict"] == LABEL_REFUTED and not alignment.get("allow_contradicted", True):
            result["verdict"] = LABEL_NEI
            result["reason"] = str(alignment["mismatch_reason"] or "contextual_only")
        return result
    except Exception as exc:
        logger.warning(f"[NLI] Inference failed: {exc}")
        return _nei_result(confidence=0.0, reason="inference_error")


def _verify_raw(claim: str, evidence: str, threshold: float) -> dict:
    """Run sequence classification with premise=evidence, hypothesis=claim.
    Both premise and hypothesis are lowercased consistently so cased DeBERTa-v3
    tokenization never treats case differences between premise and hypothesis as contradiction.
    """
    import torch

    cache = _load_raw_model()
    tokenizer = cache["tokenizer"]
    model_raw = cache["model_raw"]
    active_model = cache["model_name"]

    # Standard NLI order: (premise, hypothesis) = (evidence, claim)
    inputs = tokenizer(
        evidence.lower(),
        claim.lower(),
        truncation=True,
        max_length=MAX_LEN,
        return_tensors="pt",
    )

    with torch.no_grad():
        logits = model_raw(**inputs).logits[0]
        probs = torch.softmax(logits, dim=-1).tolist()

    id2label = getattr(model_raw.config, "id2label", {}) or {}
    scores = {}
    for idx, prob in enumerate(probs):
        raw_lbl = str(id2label.get(idx, f"label_{idx}")).strip().lower()
        scores[raw_lbl] = float(prob)

    top_hf = max(scores, key=scores.get)
    top_p = scores[top_hf]
    verdict = HF_LABEL_MAP.get(top_hf, LABEL_NEI)

    # Never force a verdict when confidence is below threshold
    if top_p < threshold:
        verdict = LABEL_NEI

    return {
        "verdict": verdict,
        "confidence": round(top_p, 4),
        "scores": {
            "entailment": round(scores.get("entailment", scores.get("label_1", 0.0)), 4),
            "neutral": round(scores.get("neutral", scores.get("label_2", 0.0)), 4),
            "contradiction": round(scores.get("contradiction", scores.get("label_0", 0.0)), 4),
        },
        "model": active_model,
    }


def _nei_result(confidence: float, reason: str = "") -> dict:
    return {
        "verdict": LABEL_NEI,
        "confidence": confidence,
        "scores": {
            "entailment": 0.0,
            "neutral": 1.0,
            "contradiction": 0.0,
        },
        "model": MODEL_NAME,
        "reason": reason,
    }


if __name__ == "__main__":
    test_pairs = [
        (
            "The Earth is flat.",
            "Scientific consensus and satellite imagery confirm the Earth is an oblate spheroid.",
        ),
        (
            "Water boils at 100°C at sea level.",
            "At standard atmospheric pressure (101.3 kPa), water boils at exactly 100 degrees Celsius.",
        ),
        (
            "Coffee cures cancer.",
            None,
        ),
    ]

    for c, e in test_pairs:
        res = verify(c, e)
        print(f"\nClaim:    {c}")
        print(f"Evidence: {str(e)[:80] if e else '(none)'}")
        print(f"Verdict:  {res['verdict']}  (confidence: {res['confidence']:.3f})")
        print(f"Scores:   {res['scores']}")
