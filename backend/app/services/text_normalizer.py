"""
CredLearn AI - Shared Text & Claim Normalization Utilities
Ensures case-insensitive, whitespace- and punctuation-normalized processing
while preserving important words, numbers, dates, names, and negations.
"""
import re
from typing import Optional

_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200d\ufeff]")
_SPACE_RE = re.compile(r"\s+")
_MULTI_PUNCT_RE = re.compile(r"([!?.]){2,}")


def normalize_claim_text(text: Optional[str]) -> str:
    """
    Normalize unnecessary spaces, control characters, smart quotes, and repeated
    punctuation without altering meaning, numbers, dates, names, or negations.
    """
    if not text:
        return ""
    s = _CTRL_RE.sub(" ", text)
    s = (
        s.replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u2014", "-")
        .replace("\u2013", "-")
    )
    # Collapse repeated spaces and trim
    s = _SPACE_RE.sub(" ", s).strip()
    # Collapse spaces before punctuation (e.g., "word ." -> "word.")
    s = re.sub(r"\s+([,.;:!?])", r"\1", s)
    # Collapse repeated terminal punctuation (e.g., "!!!" -> ".", "??" -> "?", "..." -> ".")
    s = re.sub(r"!{2,}", ".", s)
    s = re.sub(r"\?{2,}", "?", s)
    s = re.sub(r"\.{2,}", ".", s)
    # Convert single trailing '!' on declarative statements to '.' so NLI/search treat it uniformly
    if s.endswith("!") and not s.endswith("?!"):
        s = s[:-1] + "."
    return s.strip()


def canonicalize_for_verification(text: Optional[str]) -> str:
    """
    Produce a deterministic, case-insensitive canonical representation of a claim
    for evidence retrieval and NLI verification.
    Preserves numbers, dates, negations (not, n't, no, never), and words.
    """
    s = normalize_claim_text(text)
    return s.lower()


def normalize_search_query(text: Optional[str], max_len: int = 300) -> str:
    """
    Produce a deterministic, case-insensitive search query for Tavily / Wikipedia / KB.
    Strips trailing sentence punctuation while preserving words, numbers, dates, and negations.
    """
    s = canonicalize_for_verification(text)
    s = s.rstrip(".!?,;:")
    return s[:max_len].strip()
