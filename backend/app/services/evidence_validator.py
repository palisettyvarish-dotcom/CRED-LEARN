"""
CredLearn AI - Evidence Relevance, Temporal/Numerical Alignment & False Positive Guards
Validates whether retrieved evidence actually establishes the exact proposition
before or alongside DeBERTa NLI classification.
"""
import re
from typing import Dict, List, Optional, Set, Tuple

_STOPWORDS = {
    "the", "and", "for", "are", "but", "not", "you", "all", "can", "had",
    "her", "was", "one", "our", "out", "has", "his", "how", "its", "may",
    "this", "that", "with", "from", "have", "they", "been", "were",
    "what", "when", "where", "which", "their", "there", "about", "into",
    "did", "does", "will", "would", "could", "should", "than", "then",
    "also", "more", "most", "some", "such", "only", "over", "under",
}

_NEGATION_RE = re.compile(
    r"\b(?:not|n't|never|no|none|neither|nor|nothing|nowhere|nobody|without|cannot|can't|won't|didn't|doesn't|isn't|aren't|wasn't|weren't|failed\s+to|refused\s+to)\b",
    re.IGNORECASE,
)

_YEAR_RE = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})\b")
_NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?%?\b")

_MONTHS = (
    "january|february|march|april|may|june|july|august|september|october|november|december|"
    "jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
)
_DATE_DM_RE = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({_MONTHS})\b", re.IGNORECASE)
_DATE_MD_RE = re.compile(rf"\b({_MONTHS})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b", re.IGNORECASE)

_MONTH_NORM = {
    "jan": "january", "feb": "february", "mar": "march", "apr": "april",
    "jun": "june", "jul": "july", "aug": "august", "sep": "september",
    "sept": "september", "oct": "october", "nov": "november", "dec": "december",
}


def content_tokens(text: str) -> Set[str]:
    return {
        w for w in re.findall(r"[a-z0-9]+", text.lower())
        if (len(w) >= 3 or w.isdigit()) and w not in _STOPWORDS
    }


_YEAR_QUANTITY_FOLLOW_RE = re.compile(
    r"^\s*(?:runs?|wickets?|goals?|points?|matches?|games?|centuries|medals?|titles?|"
    r"meters?|metres?|km|kilometers?|kilometres?|miles?|feet|ft|kg|kilograms?|grams?|"
    r"dollars?|euros?|pounds?|people|users?|students?|attendees?|participants?|visitors?|members?|employees?|soldiers?|"
    r"species|islands|stars|galaxies|calories|liters?|litres?|watts?|volts?|times|"
    r"million|billion|thousand|%|percent|years?|days?|hours?|minutes?|seconds?|degrees?|°|"
    r"test\s+runs?|odi\s+runs?|t20\s+runs?)\b",
    re.IGNORECASE,
)
_NUMBER_WORD_MAP = {
    "zero": 0.0, "one": 1.0, "two": 2.0, "three": 3.0, "four": 4.0, "five": 5.0,
    "six": 6.0, "seven": 7.0, "eight": 8.0, "nine": 9.0, "ten": 10.0,
    "eleven": 11.0, "twelve": 12.0, "thirteen": 13.0, "fourteen": 14.0, "fifteen": 15.0,
    "sixteen": 16.0, "seventeen": 17.0, "eighteen": 18.0, "nineteen": 19.0, "twenty": 20.0,
}

_NUMBER_WITH_UNIT_RE = re.compile(
    r"(?<![,\d])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(%|percent|million|billion|trillion|thousand|k\b|m\b|b\b)?",
    re.IGNORECASE,
)

_EXACT_NUM_RE = re.compile(
    r"\b(?:exactly|precisely|only|total\s+of|career\s+total|record\s+of|equals?|=|boiling\s+point|freezing\s+point|atomic\s+number|elevation|height|population)\b",
    re.IGNORECASE,
)
_AT_LEAST_NUM_RE = re.compile(
    r"\b(?:at\s+least|more\s+than|over|greater\s+than|exceeded|surpassed|reached|scored|won|hit|made|wrote|published|earned|gained|achieved|completed|played)\b|>=|>",
    re.IGNORECASE,
)
_AT_MOST_NUM_RE = re.compile(
    r"\b(?:at\s+most|less\s+than|fewer\s+than|under|below|up\s+to)\b|<=|<",
    re.IGNORECASE,
)
_APPROX_NUM_RE = re.compile(
    r"\b(?:about|around|approximately|roughly|nearly|almost|circa)\b|~",
    re.IGNORECASE,
)

_SPORTS_FORMATS = ("test", "odi", "t20", "ipl")


def extract_years(text: str) -> Set[str]:
    years: Set[str] = set()
    for m in _YEAR_RE.finditer(text):
        # Ignore numbers that are part of comma-separated numbers like 9,230
        start, end = m.start(), m.end()
        if start > 0 and text[start - 1] == ",":
            continue
        if end < len(text) and text[end] == ",":
            continue
        # Ignore 4-digit quantities followed by unit/metric nouns (e.g. "2000 Test runs")
        if _YEAR_QUANTITY_FOLLOW_RE.match(text[end:end + 25]):
            continue
        years.add(m.group(1))
    return years


def extract_numbers(text: str) -> Set[str]:
    # Exclude extracted years from general numeric check (handled separately)
    years = extract_years(text)
    nums: Set[str] = set()
    for raw_num, unit in _NUMBER_WITH_UNIT_RE.findall(text):
        clean = raw_num.replace(",", "")
        if clean in years and not unit:
            continue
        u = (unit or "").lower()
        if u in ("%", "percent"):
            nums.add(f"{clean}%")
        else:
            nums.add(clean)
    for w in re.findall(r"\b[a-z]+\b", text.lower()):
        if w in _NUMBER_WORD_MAP:
            nums.add(str(int(_NUMBER_WORD_MAP[w])))
    return nums


def extract_numeric_floats(text: str) -> List[float]:
    """Extract normalized float values (handling commas, number words, and million/billion/k multipliers)."""
    years = extract_years(text)
    mult_map = {
        "thousand": 1e3, "k": 1e3,
        "million": 1e6, "m": 1e6,
        "billion": 1e9, "b": 1e9,
        "trillion": 1e12,
    }
    vals: List[float] = []
    for raw_num, unit in _NUMBER_WITH_UNIT_RE.findall(text):
        clean = raw_num.replace(",", "")
        if clean in years and not unit:
            continue
        try:
            val = float(clean)
        except ValueError:
            continue
        u = (unit or "").lower()
        if u in mult_map:
            val *= mult_map[u]
        vals.append(val)
    for w in re.findall(r"\b[a-z]+\b", text.lower()):
        if w in _NUMBER_WORD_MAP:
            vals.append(_NUMBER_WORD_MAP[w])
    return vals


def classify_numerical_mode(claim: str) -> str:
    """Classify how numbers in the claim should be compared: exact | at_least | at_most | approximate."""
    if _EXACT_NUM_RE.search(claim):
        return "exact"
    if _APPROX_NUM_RE.search(claim):
        return "approximate"
    if _AT_MOST_NUM_RE.search(claim):
        return "at_most"
    if _AT_LEAST_NUM_RE.search(claim) and "%" not in claim:
        return "at_least"
    return "exact"


def extract_day_month_pairs(text: str) -> Set[Tuple[str, str]]:
    pairs: Set[Tuple[str, str]] = set()
    for day, mon in _DATE_DM_RE.findall(text):
        m = _MONTH_NORM.get(mon.lower(), mon.lower())
        pairs.add((str(int(day)), m))
    for mon, day in _DATE_MD_RE.findall(text):
        m = _MONTH_NORM.get(mon.lower(), mon.lower())
        pairs.add((str(int(day)), m))
    return pairs


def has_negation(text: str) -> bool:
    return bool(_NEGATION_RE.search(text))


_SINGULAR_ROLE_RE = re.compile(
    r"\b([a-z0-9][a-z0-9\s\-]{1,35}?)\s+(?:is|was)\s+the\s+(capital|founder|inventor|author|president|prime minister|ceo|largest|highest|tallest|longest|smallest)\s+(?:of|in|on)\s+([a-z0-9][a-z0-9\s\-]{1,35})",
    re.IGNORECASE,
)


_SUPERLATIVE_CLAIM_RE = re.compile(
    r"\bthe\s+(?:largest|biggest|highest|tallest|longest|deepest|oldest|fastest|richest|most\s+\w+)\b",
    re.IGNORECASE,
)
_SUPERLATIVE_EXCEPTION_RE = re.compile(
    r"(?:"
    r"\b(?:after|second\s+only\s+to|behind|next\s+to|besides|aside\s+from|except\s+for|other\s+than)\s+[^,\.]{2,50},\s*[^\.]{0,60}\b(?:is|was)\s+the\s+(?:largest|biggest|highest|tallest|longest|deepest|oldest|fastest|richest|most\s+\w+)\b"
    r"|\b(?:is|was)\s+the\s+(?:largest|biggest|highest|tallest|longest|deepest|oldest|fastest|richest|most\s+\w+)\b[^\.]{0,50}\b(?:after|behind|next\s+to|second\s+to)\s+[^\.]{2,40}"
    r")",
    re.IGNORECASE,
)


def detect_superlative_exception(claim: str, evidence: str) -> bool:
    """
    Detect qualified ranking statements like 'After the Pacific Ocean, the Atlantic Ocean
    is the largest ocean on Earth' that refute an unqualified superlative claim.
    """
    if not _SUPERLATIVE_CLAIM_RE.search(claim):
        return False
    return bool(_SUPERLATIVE_EXCEPTION_RE.search(evidence))


def detect_competing_entity_conflict(claim: str, evidence: str) -> bool:
    """
    Detect structural singular-role conflicts, e.g.:
    Claim: 'X is the capital of Y' vs Evidence: 'Z is the capital of Y' (X != Z, X absent in evidence).
    """
    c_match = _SINGULAR_ROLE_RE.search(claim)
    if not c_match:
        return False
    c_subj, c_role, c_obj = [g.strip().lower() for g in c_match.groups()]
    for e_subj, e_role, e_obj in _SINGULAR_ROLE_RE.findall(evidence):
        e_subj = e_subj.strip().lower()
        e_role = e_role.strip().lower()
        e_obj = e_obj.strip().lower()
        if e_role == c_role and (c_obj in e_obj or e_obj in c_obj):
            if e_subj != c_subj and c_subj not in evidence.lower():
                return True
    return False


_LIFESPAN_RE = re.compile(
    r"\((?:[^()]*?\b)?(1[0-9]{3}|20[0-9]{2})\s*[–\-—]\s*(?:[^()]*?\b)?(1[0-9]{3}|20[0-9]{2}|present)?\)",
    re.IGNORECASE,
)
_BORN_YEAR_CLAIM_RE = re.compile(r"\bwas\s+born\s+(?:in|on)\b.*?\b(1[0-9]{3}|20[0-9]{2})\b", re.IGNORECASE)
_DIED_YEAR_CLAIM_RE = re.compile(r"\bdied\s+(?:in|on)\b.*?\b(1[0-9]{3}|20[0-9]{2})\b", re.IGNORECASE)


def _is_different_biographical_subject(claim: str, evidence: str) -> bool:
    """Detect when a biographical snippet is about a namesake/relative (e.g. 'Hans Albert Einstein' vs 'Albert Einstein')."""
    m = re.match(r"^\s*([a-z][a-z\.\-\']+(?:\s+[a-z][a-z\.\-\']+){1,3})\s+(?:was|is)\s+(?:born|died)\b", claim, re.IGNORECASE)
    if not m:
        return False
    subj = m.group(1).strip().lower()
    ev_head = evidence[:80].lower()
    if subj in ev_head:
        idx = ev_head.find(subj)
        if idx > 0 and ev_head[idx - 1].isspace():
            preceding = ev_head[:idx].strip().split()[-1] if ev_head[:idx].strip() else ""
            if preceding and preceding not in ("of", "physicist", "scientist", "author", "poet", "king", "queen", "president", "the", "about"):
                return True
    return False


def check_biographical_lifespan(claim: str, evidence: str) -> Tuple[bool, bool]:
    """
    Check standard encyclopedic lifespan notation '(1879–1955)' against
    'born in YYYY' or 'died in YYYY' claims.
    Returns (satisfied, contradicted).
    """
    born_m = _BORN_YEAR_CLAIM_RE.search(claim)
    died_m = _DIED_YEAR_CLAIM_RE.search(claim)
    if not born_m and not died_m:
        return False, False
    lifespans = _LIFESPAN_RE.findall(evidence)
    if not lifespans:
        return False, False
    if born_m:
        target = born_m.group(1)
        if any(b == target for b, _ in lifespans):
            return True, False
        # Only contradict if the evidence's opening sentence is directly about the exact named person
        ev_head = evidence[:120].lower()
        subj_prefix = claim.split(" was born")[0].strip().lower()
        if not subj_prefix or subj_prefix not in ev_head:
            return False, False
        if any(w in ev_head for w in ("family", "relatives", "son of", "daughter of", "brother of", "sister of")):
            return False, False
        idx = ev_head.find(subj_prefix)
        if idx > 0 and ev_head[idx - 1].isspace():
            preceding_word = ev_head[:idx].strip().split()[-1] if ev_head[:idx].strip() else ""
            if preceding_word and preceding_word not in ("of", "physicist", "scientist", "author", "poet", "king", "queen", "president", "the"):
                return False, False
        return False, True
    if died_m:
        target = died_m.group(1)
        if any(d == target for _, d in lifespans if d and d.isdigit()):
            return True, False
        if any(d and d.isdigit() for _, d in lifespans):
            return False, True
    return False, False


_COMMON_SENTENCE_STARTERS = {
    "the", "a", "an", "in", "on", "at", "by", "for", "with", "according",
    "international", "scientists", "researchers", "astronomers", "experts",
    "one", "some", "many", "most", "all", "this", "that", "these", "those",
    "however", "meanwhile", "additionally", "furthermore", "world",
}


def extract_named_entities(text: str) -> Set[str]:
    """Extract capitalized proper nouns / acronyms (excluding common sentence starters)."""
    entities: Set[str] = set()
    for tok in re.findall(r"\b[A-Z][A-Za-z0-9\-]{1,}\b", text or ""):
        low = tok.lower()
        if low not in _STOPWORDS and low not in _COMMON_SENTENCE_STARTERS:
            entities.add(low)
    return entities


def check_proposition_alignment(claim: str, evidence: str) -> Dict[str, object]:
    """
    Check topical overlap, year/date alignment, numerical alignment, and entity conflicts
    between a claim and an evidence passage.

    Returns:
      {
        "is_relevant": bool,
        "allow_supported": bool,
        "allow_contradicted": bool,
        "competing_entity_conflict": bool,
        "mismatch_reason": Optional[str],
        "overlap_ratio": float,
      }
    """
    c_tokens = content_tokens(claim)
    e_tokens = content_tokens(evidence)

    if not c_tokens:
        return {
            "is_relevant": False,
            "allow_supported": False,
            "allow_contradicted": False,
            "competing_entity_conflict": False,
            "mismatch_reason": "empty_claim",
            "overlap_ratio": 0.0,
        }

    shared = c_tokens & e_tokens
    overlap_ratio = len(shared) / max(len(c_tokens), 1)
    competing_conflict = detect_competing_entity_conflict(claim, evidence)

    if not shared:
        return {
            "is_relevant": False,
            "allow_supported": False,
            "allow_contradicted": False,
            "competing_entity_conflict": False,
            "mismatch_reason": "no_topical_overlap",
            "overlap_ratio": 0.0,
        }

    # Require minimal coverage for multi-word claims to avoid single-word / homonym false positives & contradictions
    if len(c_tokens) >= 4 and (len(shared) < 2 or overlap_ratio < 0.25):
        return {
            "is_relevant": True,
            "allow_supported": False,
            "allow_contradicted": False,
            "competing_entity_conflict": competing_conflict,
            "mismatch_reason": "weak_entity_coverage",
            "overlap_ratio": round(overlap_ratio, 3),
        }

    if _is_different_biographical_subject(claim, evidence):
        return {
            "is_relevant": True,
            "allow_supported": False,
            "allow_contradicted": False,
            "competing_entity_conflict": False,
            "mismatch_reason": "different_biographical_subject",
            "overlap_ratio": round(overlap_ratio, 3),
        }

    # Named-entity / acronym guard: if the claim names >= 2 specific entities (e.g. NASA, ESA, WASP-96b)
    # and NONE of them appear in the evidence, the passage is off-target and cannot support or contradict.
    c_entities = extract_named_entities(claim)
    if len(c_entities) >= 2 and not (c_entities & e_tokens):
        return {
            "is_relevant": True,
            "allow_supported": False,
            "allow_contradicted": False,
            "competing_entity_conflict": False,
            "mismatch_reason": "entity_mismatch",
            "overlap_ratio": round(overlap_ratio, 3),
        }

    # Year alignment check
    c_years = extract_years(claim)
    e_years = extract_years(evidence)
    if c_years and e_years and not (c_years & e_years):
        return {
            "is_relevant": True,
            "allow_supported": False,
            "allow_contradicted": True,
            "competing_entity_conflict": competing_conflict,
            "mismatch_reason": "year_mismatch",
            "overlap_ratio": round(overlap_ratio, 3),
        }

    # Explicit day-month date alignment check
    c_dates = extract_day_month_pairs(claim)
    e_dates = extract_day_month_pairs(evidence)
    if c_dates and e_dates and not (c_dates & e_dates):
        return {
            "is_relevant": True,
            "allow_supported": False,
            "allow_contradicted": True,
            "competing_entity_conflict": competing_conflict,
            "mismatch_reason": "date_mismatch",
            "overlap_ratio": round(overlap_ratio, 3),
        }

    # Sports format compatibility check (e.g. Test vs ODI vs T20)
    c_formats = {fmt for fmt in _SPORTS_FORMATS if re.search(rf"\b{fmt}\b", claim, re.IGNORECASE)}
    if c_formats:
        e_formats = {fmt for fmt in _SPORTS_FORMATS if re.search(rf"\b{fmt}\b", evidence, re.IGNORECASE)}
        if e_formats and not (c_formats & e_formats):
            return {
                "is_relevant": True,
                "allow_supported": False,
                "allow_contradicted": False,
                "competing_entity_conflict": False,
                "sports_format_mismatch": True,
                "mismatch_reason": "sports_format_mismatch",
                "overlap_ratio": round(overlap_ratio, 3),
            }

    # Numerical / percentage alignment check with milestone, at_most, approximate, and exact modes
    c_nums = extract_numbers(claim)
    e_nums = extract_numbers(evidence)
    numerical_satisfied = False
    numerical_contradicted = False
    if c_nums and e_nums and not (c_nums & e_nums):
        c_floats = extract_numeric_floats(claim)
        e_floats = extract_numeric_floats(evidence)
        mode = classify_numerical_mode(claim)
        if c_floats and e_floats:
            target = c_floats[0]
            if mode == "at_least":
                if any(ev >= target for ev in e_floats):
                    numerical_satisfied = True
                elif re.search(r"\b(?:career|total|finished\s+with|retired\s+with)\b", evidence, re.IGNORECASE) and max(e_floats) < target:
                    numerical_contradicted = True
                else:
                    return {
                        "is_relevant": True,
                        "allow_supported": False,
                        "allow_contradicted": True,
                        "competing_entity_conflict": competing_conflict,
                        "mismatch_reason": "number_mismatch",
                        "overlap_ratio": round(overlap_ratio, 3),
                    }
            elif mode == "at_most":
                if any(ev <= target for ev in e_floats):
                    numerical_satisfied = True
                else:
                    numerical_contradicted = True
            elif mode == "approximate":
                tol = max(abs(target) * 0.15, 1.0)
                if any(abs(ev - target) <= tol for ev in e_floats):
                    numerical_satisfied = True
                else:
                    return {
                        "is_relevant": True,
                        "allow_supported": False,
                        "allow_contradicted": True,
                        "competing_entity_conflict": competing_conflict,
                        "mismatch_reason": "number_mismatch",
                        "overlap_ratio": round(overlap_ratio, 3),
                    }
            else:
                # Exact numerical mode: allow tiny float rounding (0.5%) if not a percentage
                if any(abs(ev - target) <= max(abs(target) * 0.002, 1e-6) for ev in e_floats):
                    numerical_satisfied = True
                else:
                    return {
                        "is_relevant": True,
                        "allow_supported": False,
                        "allow_contradicted": True,
                        "competing_entity_conflict": competing_conflict,
                        "mismatch_reason": "number_mismatch",
                        "overlap_ratio": round(overlap_ratio, 3),
                    }
        else:
            return {
                "is_relevant": True,
                "allow_supported": False,
                "allow_contradicted": True,
                "competing_entity_conflict": competing_conflict,
                "mismatch_reason": "number_mismatch",
                "overlap_ratio": round(overlap_ratio, 3),
            }

    bio_satisfied, bio_contradicted = check_biographical_lifespan(claim, evidence)

    # Subject presence guard for contradictions: if the claim's named subject is absent
    # from the evidence and no competing-entity conflict was detected, do not mark as CONTRADICTS.
    subj_absent_no_conflict = False
    subj_m = re.match(r"^\s*([a-z][a-z0-9\-]{2,})\s+(?:is|was|are|were|has|have|had)\b", claim.lower())
    if subj_m and subj_m.group(1) not in _STOPWORDS and subj_m.group(1) not in ("the", "this", "that"):
        if subj_m.group(1) not in e_tokens and not competing_conflict:
            subj_absent_no_conflict = True

    superlative_exception = detect_superlative_exception(claim, evidence)

    return {
        "is_relevant": True,
        "allow_supported": not competing_conflict and not numerical_contradicted and not bio_contradicted and not superlative_exception,
        "allow_contradicted": not subj_absent_no_conflict,
        "competing_entity_conflict": competing_conflict or superlative_exception,
        "numerical_satisfied": numerical_satisfied or bio_satisfied,
        "numerical_contradicted": numerical_contradicted or bio_contradicted,
        "mismatch_reason": (
            "superlative_exception_conflict" if superlative_exception
            else "competing_entity_conflict" if competing_conflict
            else None
        ),
        "overlap_ratio": round(overlap_ratio, 3),
    }


def evaluate_math_claim(claim: str) -> Optional[Dict[str, object]]:
    """
    Safely evaluate simple mathematical/arithmetic assertions (e.g. '2 + 2 = 4',
    '12 * 12 equals 144', 'The square root of 144 is 12', '15% of 200 is 30').
    Returns {'supported': bool, 'explanation': str} or None if not a pure math expression.
    """
    import ast
    import math
    import operator

    s = (claim or "").strip().rstrip(".!")
    if not s:
        return None

    # Pattern 1: "square root of X is/equals Y"
    sqrt_m = re.match(
        r"^(?:the\s+)?square\s+root\s+of\s+(-?\d+(?:\.\d+)?)\s+(?:is|equals|=)\s+(-?\d+(?:\.\d+)?)$",
        s,
        re.IGNORECASE,
    )
    if sqrt_m:
        x, y = float(sqrt_m.group(1)), float(sqrt_m.group(2))
        if x >= 0:
            actual = math.sqrt(x)
            ok = abs(actual - y) <= 1e-6
            return {
                "supported": ok,
                "explanation": f"Mathematical evaluation: sqrt({x:g}) = {actual:g} (claimed {y:g}).",
            }

    # Pattern 2: "P% of X is/equals Y"
    pct_m = re.match(
        r"^(\d+(?:\.\d+)?)%\s+of\s+(-?\d+(?:\.\d+)?)\s+(?:is|equals|=)\s+(-?\d+(?:\.\d+)?)$",
        s,
        re.IGNORECASE,
    )
    if pct_m:
        p, x, y = float(pct_m.group(1)), float(pct_m.group(2)), float(pct_m.group(3))
        actual = (p / 100.0) * x
        ok = abs(actual - y) <= 1e-6
        return {
            "supported": ok,
            "explanation": f"Mathematical evaluation: {p:g}% of {x:g} = {actual:g} (claimed {y:g}).",
        }

    # Pattern 3: "<expr> = <rhs>" or "<expr> equals <rhs>" or "<expr> is <rhs>"
    eq_m = re.match(r"^(.+?)\s*(?:=|\bequals\b|\bis\b)\s*(-?\d+(?:\.\d+)?)$", s, re.IGNORECASE)
    if not eq_m:
        return None
    lhs_raw, rhs_raw = eq_m.group(1).strip(), eq_m.group(2).strip()
    lhs = (
        lhs_raw.replace("×", "*")
        .replace("÷", "/")
        .replace("−", "-")
        .replace("^", "**")
    )
    if not re.fullmatch(r"[\d\.\s\+\-\*\/\(\)]+", lhs):
        return None
    if not any(op in lhs for op in ("+", "-", "*", "/")):
        return None

    ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    def _eval(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            right = _eval(node.right)
            if isinstance(node.op, ast.Div) and right == 0:
                raise ZeroDivisionError()
            return ops[type(node.op)](_eval(node.left), right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in ops:
            return ops[type(node.op)](_eval(node.operand))
        raise ValueError("Unsupported AST node")

    try:
        actual = _eval(ast.parse(lhs, mode="eval").body)
        claimed = float(rhs_raw)
        ok = abs(actual - claimed) <= 1e-6
        return {
            "supported": ok,
            "explanation": f"Mathematical evaluation: {lhs_raw} = {actual:g} (claimed {claimed:g}).",
        }
    except Exception:
        return None


def deduplicate_evidence_items(items: list) -> list:
    """
    Remove duplicate or near-duplicate syndicated evidence snippets (>80% token overlap)
    so copies of the same report do not inflate corroboration count.
    """
    unique = []
    seen_token_sets: List[Set[str]] = []

    for item in items:
        snippet = getattr(item, "snippet", "") or (item.get("snippet", "") if isinstance(item, dict) else "")
        toks = content_tokens(snippet)
        is_dup = False
        if toks:
            for prev in seen_token_sets:
                union = len(toks | prev)
                if union > 0 and (len(toks & prev) / union) >= 0.80:
                    is_dup = True
                    break
        if not is_dup:
            seen_token_sets.append(toks)
            unique.append(item)

    return unique
