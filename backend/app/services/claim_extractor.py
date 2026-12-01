"""
CredLearn AI (TruthGuard) - Claim Extractor & Headline Analyzer
Breaks lengthy articles or selected passages into discrete, atomic, verifiable factual claims,
filters out bylines/opinions/boilerplate, evaluates headline-content alignment, and detects sensationalism.
"""
import re
from typing import List, Set
from app.models.schemas import HeadlineAnalysis, HeadlineStance
from app.services.text_normalizer import normalize_claim_text, canonicalize_for_verification

SENSATIONAL_WORDS = {
    "shocking", "unbelievable", "miracle", "bombshell", "jaw-dropping", "exposed",
    "secret", "they don't want you to know", "cure", "devastating", "conspiracy",
    "hidden truth", "disaster", "urgent", "breaking", "furious", "slams", "destroys",
    "mind-blowing", "panic", "meltdown", "insane", "nightmare", "vanishes", "astonishing", "miraculous"
}

EMOTIONAL_PATTERNS = [
    (r'!\s*$', "Excessive exclamation punctuation"),
    (r'\b(?:SHOCKING|EXPOSED|ALERT|WARNING|BOMBSHELL)\b', "All-caps sensationalist framing"),
    (r'will (?:blow your mind|shock you|make you cry)', "Classic clickbait engagement hook"),
    (r'you won\'t believe', "Curiosity gap clickbait pattern"),
    (r'(?:cures?|eradicates?|eliminates?)\s+(?:cancer|diabetes|all diseases)', "Exaggerated medical absolute claim"),
    (r'(?:drops? to (?:absolute )?0%|drops? to zero|crisis (?:vanishes|over))', "Premature absolute economic conclusion")
]

# Patterns for bylines, journalist designations, and web boilerplate
_BYLINE_SEGMENT_RE = re.compile(
    r'^(?:'
    r'by\s+[A-Z][a-zA-Z\.\-\']+(?:\s+[A-Z][a-zA-Z\.\-\']+){0,4}'
    r'|[A-Z][a-zA-Z\.\-\']+(?:\s+[A-Z][a-zA-Z\.\-\']+){1,3},\s*'
    r'(?:[A-Z][a-zA-Z\s]{1,30}\s+)?'
    r'(?:correspondent|reporter|editor|journalist|columnist|writer|analyst|bureau\s+chief|staff\s+writer)'
    r'|(?:reuters|associated\s+press|ap\s+news|bbc\s+news|cnn|bloomberg|afp)\s*(?:staff|reporting)?'
    r'|(?:updated|published|posted|modified)\s+(?:on\s+)?(?:[A-Z][a-z]+\s+\d+|\d{1,2}[\/\-]\d{1,2}|\d+\s+(?:min|hour|day)s?\s+ago)'
    r'|(?:image\s+(?:source|caption|credit)|photo\s*(?:credit|by)|getty\s+images|shutterstock|reuters\/[a-z]+)'
    r'|(?:read\s+more|see\s+also|related\s+articles?|advertisement|sponsored\s+content|subscribe\s+now|sign\s+up|share\s+this|follow\s+us)'
    r')[\s\.\:\|\-–—]*$',
    re.IGNORECASE,
)

_INLINE_BYLINE_PREFIX_RE = re.compile(
    r'^(?:'
    r'(?:By\s+[A-Z][a-zA-Z\.\-\']+(?:\s+[A-Z][a-zA-Z\.\-\']+){0,3}\s*[\|\-–—\.]\s*)'
    r'|(?:[A-Z][a-zA-Z\.\-\']+(?:\s+[A-Z][a-zA-Z\.\-\']+){1,2},\s*'
    r'(?:[A-Z][a-zA-Z\s]{1,25}\s+)?'
    r'(?:correspondent|reporter|editor|journalist|columnist|writer|analyst|bureau\s+chief)\s*[\.\:\-–—]\s*)'
    r'|(?:(?:Updated|Published)\s+[^\.]{3,40}[\.\|\-–—]\s*)'
    r'|(?:(?:Image\s+caption|Photo\s+credit|Advertisement|Read\s+more|Sponsored)\s*:\s*)'
    r')',
    re.IGNORECASE,
)

_OPINION_MARKERS = (
    "i think", "i believe", "in my opinion", "in my view", "personally i",
    "we should all", "everyone should", "ought to be", "it is obvious that",
    "undoubtedly the best", "the worst ever", "hopefully", "i feel like",
)

_FACTUAL_INDICATORS = (
    "found", "reported", "confirmed", "discovered", "shows", "showed", "stated",
    "announced", "study", "researchers", "according to", "tested", "published",
    "increased", "decreased", "launched", "passed", "signed", "approved",
    "data", "percent", "%", "million", "billion", "thousand", "survey",
    "university", "institute", "agency", "government", "court", "law", "policy",
    "is", "are", "was", "were", "has", "have", "had", "will", "can", "causes",
)

_VERB_HINT_RE = re.compile(
    r'\b(?:'
    r'is|are|was|were|be|been|being|am|has|have|had|do|does|did|will|would|can|could|may|might|shall|should|must|'
    r'shows?|claims?|says?|tells?|finds?|reports?|confirms?|states?|announces?|'
    r'causes?|leads?|contains?|uses?|makes?|produces?|requires?|provides?|indicates?|suggests?|proves?|'
    r'grows?|falls?|rises?|drops?|increases?|decreases?|lowers?|raises?|doubles?|triples?|'
    r'cures?|reverses?|eliminates?|eradicates?|prevents?|treats?|heals?|kills?|stops?|blocks?|reduces?|boosts?|improves?|'
    r'affects?|impacts?|detects?|reveals?|measures?|observes?|develops?|creates?|builds?|launches?|'
    r'passes?|signs?|approves?|rejects?|bans?|supports?|opposes?|contradicts?|includes?|involves?|remains?|becomes?|works?|helps?|'
    r'boils?|freezes?|melts?|evaporates?|revolves?|orbits?|rotates?|spins?|travels?|equals?|weighs?|'
    r'consists?|comprises?|reacts?|conducts?|absorbs?|emits?|converts?|synthesizes?|belongs?|'
    r'scored?|scores?|averaged?|averages?|batted|bowled|captained|qualified|competed|defeated?|hosted?|'
    r'reigned|ruled|founded|established|ratified|abolished|declared|invaded|surrendered|elected|appointed|served|succeeded|preceded|occurred|lasted|'
    r'born|died|borders?|flows?|empties|spans?|covers?|lies|situated|located|connects?|separates?|'
    r'exceeds?|divides?|multiplies?|sums?|exports?|imports?|valued|trades?|operates?|employs?|'
    r'began|begun|built|became|become|came|come|found|gave|given|grew|grown|held|holds|kept|knew|known|'
    r'left|lost|made|met|paid|put|ran|run|said|saw|seen|sent|set|sold|spent|spoke|spoken|stood|'
    r'taken|took|told|thought|understood|went|gone|won|wrote|written|discovered|invented|authored|published|reached|hit|'
    r'[a-z]{3,}ed'
    r')\b',
    re.IGNORECASE,
)

# Abbreviations that should NOT trigger sentence splits (case-insensitive)
_ABBREV_RE = re.compile(
    r'\b(Dr|Mr|Mrs|Ms|Prof|Sr|Jr|St|vs|etc|e\.g|i\.e|Fig|No|Inc|Corp|Ltd|Co|U\.S|U\.K|Jan|Feb|Mar|Apr|Aug|Sept|Oct|Nov|Dec)\.',
    re.IGNORECASE,
)


def analyze_headline(headline: str, content: str) -> HeadlineAnalysis:
    """
    Compare headline with body content to determine if the headline makes
    stronger claims than the article supports, or uses manipulative wording.
    """
    headline_clean = headline.strip()
    headline_lower = headline_clean.lower()
    content_lower = content.lower()

    flags: List[str] = []
    sensational_count = 0

    for word in SENSATIONAL_WORDS:
        if re.search(rf'\b{re.escape(word)}\b', headline_lower):
            sensational_count += 1
            flags.append(f"Sensationalist word: '{word}'")

    for pattern, desc in EMOTIONAL_PATTERNS:
        if re.search(pattern, headline_clean, flags=re.IGNORECASE):
            sensational_count += 2
            flags.append(desc)

    base_score = min(sensational_count * 20, 100)

    qualifier_words = [
        "preliminary", "early study", "unconfirmed", "disputed",
        "ongoing investigation", "alleged", "yet to be proven", "mice trial", "animal model"
    ]
    absolute_terms = [
        "100% cure", "miracle cure", "drops to zero", "completely eliminates",
        "secret uncovered", "guaranteed fix", "eradicates all"
    ]
    headline_has_absolute = any(abs_term in headline_lower for abs_term in absolute_terms)
    content_has_qualifiers = any(q in content_lower for q in qualifier_words)

    is_misleading = False
    stance: HeadlineStance = "Consistent"
    tone = "Neutral / Informative"

    if base_score >= 60:
        tone = "High Sensationalism / Emotional Manipulation"
    elif base_score >= 30:
        tone = "Mild Sensationalism / Clickbait"
    elif "alert" in headline_lower or "warning" in headline_lower:
        tone = "Urgent / Alarmist"

    if headline_has_absolute and content_has_qualifiers:
        stance = "Exaggerated"
        is_misleading = True
        explanation = (
            "The headline makes an absolute assertion, whereas the article body introduces significant "
            "qualifiers (such as 'preliminary', 'unconfirmed', or conditional statements). The headline is stronger than what the reporting verifies."
        )
    elif sensational_count >= 3:
        stance = "Misleading"
        is_misleading = True
        explanation = (
            f"The headline employs emotionally charged or sensationalist language ({', '.join(flags[:2])}) "
            "designed to provoke outrage or urgent sharing rather than neutrally summarize the reporting."
        )
    else:
        stance = "Consistent"
        is_misleading = False
        explanation = (
            "The headline accurately reflects the key facts and proportional findings described in the article content."
        )

    return HeadlineAnalysis(
        headline_text=headline_clean,
        is_misleading=is_misleading,
        sensationalism_score=base_score,
        emotional_tone=tone,
        headline_vs_content_stance=stance,
        explanation=explanation,
        flags=flags
    )


def _strip_bylines_and_boilerplate(text: str) -> str:
    """Remove author bylines, journalist designations, and web navigation/boilerplate."""
    if not text:
        return ""

    # Process line-by-line first to drop pure metadata/nav lines
    kept_lines: List[str] = []
    for raw_line in text.splitlines():
        line = re.sub(r'\s+', ' ', raw_line).strip()
        if not line:
            continue
        if _BYLINE_SEGMENT_RE.match(line):
            continue
        # Strip inline byline prefix at the start of a paragraph
        line = _INLINE_BYLINE_PREFIX_RE.sub('', line).strip()
        if line and not _BYLINE_SEGMENT_RE.match(line):
            kept_lines.append(line)

    joined = " ".join(kept_lines)
    # Also strip inline byline prefixes after sentence boundaries
    joined = re.sub(
        r'(?<=[.!?]\s)(?:By\s+[A-Z][a-zA-Z\.\-\']+(?:\s+[A-Z][a-zA-Z\.\-\']+){0,3}\s*[\.\-–—]\s*)',
        '',
        joined,
    )
    # Strip Wikipedia/academic inline citation markers like [1], [12], [citation needed]
    joined = re.sub(r'\[\s*(?:\d+|citation needed|note \d+)\s*\]', '', joined, flags=re.IGNORECASE)
    return re.sub(r'\s+', ' ', joined).strip()


def _split_sentences(text: str) -> List[str]:
    """Split text into sentences case-insensitively while protecting abbreviations and decimals."""
    if not text:
        return []
    protected = _ABBREV_RE.sub(lambda m: m.group(1) + "<DOT>", text)
    protected = re.sub(r'(\d)\.(\d)', r'\1<DOT>\2', protected)

    # Case-insensitive split so lowercase, uppercase, and sentence case split identically
    parts = re.split(r'(?<=[.!?])\s+(?=[A-Za-z0-9"\'\(])', protected)
    return [normalize_claim_text(p.replace("<DOT>", ".")) for p in parts if p.strip()]


def _split_compound_into_atomic(sentence: str) -> List[str]:
    """
    Split compound sentences into atomic claims when both clauses are independent
    factual statements (contain a verb and sufficient length).
    Works identically regardless of letter casing.
    """
    candidates = re.split(r';\s+', sentence)
    atomic: List[str] = []

    for cand in candidates:
        cand = cand.strip()
        subparts = re.split(
            r',\s+(?:and|while|whereas)\s+(?=[A-Za-z0-9])',
            cand,
            flags=re.IGNORECASE,
        )
        if len(subparts) > 1 and all(len(p.strip()) >= 20 and _VERB_HINT_RE.search(p) for p in subparts):
            for p in subparts:
                p = normalize_claim_text(p.strip().rstrip(',;'))
                if p and not p.endswith(('.', '!', '?')):
                    p += '.'
                if p:
                    atomic.append(p)
        else:
            atomic.append(normalize_claim_text(cand))

    return atomic


def _is_valid_factual_claim(text: str) -> bool:
    """Filter out questions, fragments, bylines, and pure subjective opinions (case-insensitive)."""
    s = normalize_claim_text(text)
    if len(s) < 20 or len(s) > 260:
        return False
    if s.endswith("?") or re.match(r'^(?:Why|How|What|Who|When|Where)\b', s, flags=re.IGNORECASE):
        return False
    if _BYLINE_SEGMENT_RE.match(s):
        return False
    if not _VERB_HINT_RE.search(s):
        return False
    s_lower = s.lower()
    if any(marker in s_lower for marker in _OPINION_MARKERS):
        return False
    return True


def _deduplicate_claims(claims: List[str]) -> List[str]:
    """Remove exact and near-exact duplicate claims preserving order."""
    seen: Set[str] = set()
    unique: List[str] = []
    for c in claims:
        c_norm = normalize_claim_text(c)
        key = re.sub(r'[^\w\s]', '', canonicalize_for_verification(c_norm)).strip()
        if key and key not in seen:
            seen.add(key)
            unique.append(c_norm)
    return unique


def extract_claims_from_selection(selected_text: str) -> List[str]:
    """
    Clean and split user-selected text into 1-5 atomic, verifiable factual claims.
    Produces identical claim boundaries regardless of input casing or extra spaces/punctuation.
    """
    cleaned = _strip_bylines_and_boilerplate(normalize_claim_text(selected_text))
    if not cleaned:
        cleaned = normalize_claim_text(selected_text)

    sentences = _split_sentences(cleaned)
    atomic_claims: List[str] = []
    for sent in sentences:
        sent = _INLINE_BYLINE_PREFIX_RE.sub('', sent).strip()
        if not sent or _BYLINE_SEGMENT_RE.match(sent):
            continue
        for part in _split_compound_into_atomic(sent):
            if _is_valid_factual_claim(part):
                atomic_claims.append(part)

    deduped = _deduplicate_claims(atomic_claims)
    if deduped:
        return deduped[:5]

    return [cleaned] if cleaned else []


def extract_claims_heuristic(content: str, title: str = "") -> List[str]:
    """
    Break down article text into distinct, atomic factual statements suitable for verification.
    Filters out bylines, journalist designations, boilerplate, headings, fragments, and opinions.
    """
    cleaned = _strip_bylines_and_boilerplate(content)
    raw_sentences = _split_sentences(cleaned)

    prioritized: List[str] = []
    secondary: List[str] = []

    cleaned_title = re.sub(r'\s*[-–—|]\s*Wikipedia$', '', (title or '').strip(), flags=re.IGNORECASE).strip()

    for s in raw_sentences:
        s_clean = _INLINE_BYLINE_PREFIX_RE.sub('', s).strip()
        if not s_clean or _BYLINE_SEGMENT_RE.match(s_clean):
            continue
        if cleaned_title and len(cleaned_title.split()) <= 5:
            s_clean = re.sub(
                r'^(?:The war|This war|The conflict|This conflict|The event|It)\b',
                cleaned_title,
                s_clean,
                count=1,
            )

        for atomic in _split_compound_into_atomic(s_clean):
            if not _is_valid_factual_claim(atomic):
                continue
            has_number = bool(re.search(r'\d+', atomic))
            lower_a = atomic.lower()
            has_keywords = any(kw in lower_a for kw in _FACTUAL_INDICATORS)
            if has_number or has_keywords:
                prioritized.append(atomic)
            else:
                secondary.append(atomic)

    # Only include title if it is a complete factual sentence (not a short heading/question)
    title_clean = _INLINE_BYLINE_PREFIX_RE.sub('', (title or "").strip()).strip()
    if (
        title_clean
        and _is_valid_factual_claim(title_clean)
        and len(title_clean.split()) >= 6
        and (title_clean.endswith(".") or bool(re.search(r'\d+', title_clean)))
    ):
        prioritized.insert(0, title_clean)

    combined = _deduplicate_claims(prioritized)
    if len(combined) < 3:
        combined = _deduplicate_claims(combined + secondary)

    # Last-resort fallback for short substantive paragraphs with uncommon verbs
    if not combined:
        fallback: List[str] = []
        for s in raw_sentences:
            s_clean = _INLINE_BYLINE_PREFIX_RE.sub('', s).strip()
            if (
                25 <= len(s_clean) <= 260
                and not s_clean.endswith("?")
                and not _BYLINE_SEGMENT_RE.match(s_clean)
                and not any(m in s_clean.lower() for m in _OPINION_MARKERS)
            ):
                fallback.append(s_clean)
            if len(fallback) >= 2:
                break
        combined = _deduplicate_claims(fallback)

    return combined[:5]
