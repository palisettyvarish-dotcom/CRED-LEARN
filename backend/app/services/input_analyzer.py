"""
CredLearn AI - Universal Input Understanding & Claim Completeness Layer
Classifies user input before evidence retrieval so incomplete sentences,
topics, questions, opinions, predictions, hypotheticals, greetings, and
commands are never forced into a SUPPORTED / REFUTED verdict.
"""
import re
from dataclasses import dataclass, field
from typing import List, Literal, Optional
from app.services.text_normalizer import normalize_claim_text
from app.services.claim_extractor import (
    _VERB_HINT_RE,
    _OPINION_MARKERS,
    extract_claims_from_selection,
)

InputType = Literal[
    "COMPLETE_CLAIM",
    "MULTIPLE_CLAIMS",
    "INCOMPLETE",
    "TOPIC_KEYWORD",
    "AMBIGUOUS",
    "QUESTION",
    "OPINION",
    "PREDICTION",
    "HYPOTHETICAL",
    "COMMAND",
    "GREETING",
]


@dataclass
class InputAnalysisResult:
    input_type: InputType
    should_verify: bool
    user_status: str
    message: str
    extracted_claims: List[str] = field(default_factory=list)
    requires_context_conditions: List[str] = field(default_factory=list)
    is_time_sensitive: bool = False
    claim_type: str = "general_factual"


_GREETING_RE = re.compile(
    r"^(?:hi|hello|hey|good\s+(?:morning|afternoon|evening)|greetings|howdy|thanks|thank\s+you|ok|okay|bye|goodbye)[\s!.,]*$",
    re.IGNORECASE,
)

_COMMAND_RE = re.compile(
    r"^(?:please\s+)?(?:explain|summarize|summarise|tell\s+me|show\s+me|check|verify|analyze|analyse|list|give\s+me|define|describe|help|simplify|generate)\b",
    re.IGNORECASE,
)

_QUESTION_START_RE = re.compile(
    r"^(?:who|what|when|where|why|how|which|whom|whose|is|are|was|were|do|does|did|can|could|will|would|should|has|have|had)\b",
    re.IGNORECASE,
)

_HYPOTHETICAL_RE = re.compile(
    r"^(?:if\s+.+|suppose\s+.+|imagine\s+(?:if\s+)?|assuming\s+.+|what\s+if\s+.+|in\s+case\s+.+|had\s+[a-z]+\s+been\b)",
    re.IGNORECASE,
)

_PREDICTION_RE = re.compile(
    r"\b(?:will\s+(?:be|win|lose|become|replace|reach|cause|happen|rise|fall|drop|grow)|is\s+going\s+to|are\s+going\s+to|expected\s+to|predicted\s+to|by\s+20(?:2[7-9]|[3-9]\d))\b",
    re.IGNORECASE,
)

_SUBJECTIVE_RE = re.compile(
    r"\b(?:i\s+think|i\s+believe|in\s+my\s+opinion|in\s+my\s+view|personally|should\s+be|ought\s+to|best\s+(?:movie|food|player|country|book|team)|worst\s+(?:movie|food|player|country|book|team)|better\s+than|worse\s+than|more\s+beautiful|most\s+amazing|overrated|underrated|delicious|boring|awesome|terrible)\b",
    re.IGNORECASE,
)

_TRAILING_INCOMPLETE_RE = re.compile(
    r"\b(?:on|in|at|to|from|by|for|of|with|around|about|into|between|under|over|through|during|before|after|since|until|"
    r"is|are|was|were|be|been|being|am|has|have|had|will|would|can|could|should|may|might|must|"
    r"the|a|an|and|or|but|because|that|which|who|where|when|than|as|"
    r"discovered|invented|created|founded|wrote|authored|won|lost|built|caused|announced|reported|stated|confirmed|measured|detected|contains|produces|causes|equals)$",
    re.IGNORECASE,
)

_AMBIGUOUS_PRONOUN_START_RE = re.compile(
    r"^(?:it|they|this|that|these|those|he|she|we)\s+(?:is|are|was|were|has|have|had|did|does|won|lost|caused|happened|started|ended)\b",
    re.IGNORECASE,
)

_AMBIGUOUS_BARE_TEMP_RE = re.compile(
    r"^(?:the\s+)?(?:temperature|speed|height|weight|distance|pressure|price|rate)\s+(?:is|was|reached|equals)\s+\d+(?:\.\d+)?\s*$",
    re.IGNORECASE,
)

_TIME_SENSITIVE_RE = re.compile(
    r"\b(?:current|currently|now|today|present|incumbent|prime\s+minister|president|ceo|ranked|ranking|world\s+record|price\s+of|latest|this\s+year|2025|2026)\b",
    re.IGNORECASE,
)

_MATH_EXPR_RE = re.compile(
    r"(?:^\s*[\d\.\(\)\s\+\-\*\/\^%=]+(?:\s*(?:of\s+[\d\.]+)?\s*(?:=|\bequals\b|\bis\b)\s*-?[\d\.]+\s*[.!]?)?$|^\s*(?:the\s+)?(?:square\s+root|cube\s+root|sum|product|difference|quotient|value\s+of\s+pi)\b)",
    re.IGNORECASE,
)
_SPORTS_RE = re.compile(
    r"\b(?:test\s+(?:runs?|wickets?|matches?|centuries?|cricket)|odi|t20|runs|wickets|goals|assists|olympic|world\s+cup|grand\s+slam|championship|scored|batting\s+average|medals?)\b",
    re.IGNORECASE,
)
_EXACT_NUM_MARKER_RE = re.compile(
    r"\b(?:exactly|precisely|only|total\s+of|career\s+total|equals?|=)\b",
    re.IGNORECASE,
)
_APPROX_NUM_MARKER_RE = re.compile(
    r"\b(?:about|around|approximately|roughly|nearly|almost|circa)\b|~",
    re.IGNORECASE,
)
_MILESTONE_NUM_MARKER_RE = re.compile(
    r"\b(?:at\s+least|more\s+than|over|greater\s+than|exceeded|surpassed|reached|scored|won|hit|made|wrote|published|earned|achieved|completed|played)\b",
    re.IGNORECASE,
)
_HISTORICAL_RE = re.compile(
    r"\b(?:1[0-9]{3}|19[0-9]{2}|20[0-9]{2}|century|ancient|war|battle|treaty|empire|dynasty|born|died|founded|established|invented|discovered|signed|ratified)\b",
    re.IGNORECASE,
)
_GEOGRAPHY_RE = re.compile(
    r"\b(?:capital|continent|ocean|sea|river|mountain|desert|country|countries|borders?|located\s+in|flows\s+through|hemisphere|equator|island)\b",
    re.IGNORECASE,
)
_SCIENCE_RE = re.compile(
    r"\b(?:atom|atomic|molecule|chemical|element|boiling|freezing|gravity|speed\s+of\s+light|planet|orbit|cell|dna|photosynthesis|evolution|energy|mass|force|celsius|kelvin|fahrenheit|vaccine|virus|bacteria|organ|blood)\b",
    re.IGNORECASE,
)
_NEGATION_CLAIM_RE = re.compile(
    r"\b(?:not|n't|never|no|none|neither|nor|cannot|can't|won't|didn't|doesn't|isn't|aren't|wasn't|weren't)\b",
    re.IGNORECASE,
)


def detect_claim_type(text: str) -> str:
    """Classify a factual claim into its primary verification domain/type."""
    s = (text or "").strip()
    if not s:
        return "general_factual"
    if _MATH_EXPR_RE.search(s) and re.search(r"\d", s):
        return "mathematical_expression"
    if _SPORTS_RE.search(s):
        return "sports_record"
    if _EXACT_NUM_MARKER_RE.search(s) and re.search(r"\d", s):
        return "numerical_exact"
    if _APPROX_NUM_MARKER_RE.search(s) and re.search(r"\d", s):
        return "numerical_approximate"
    if _MILESTONE_NUM_MARKER_RE.search(s) and re.search(r"\d", s):
        return "numerical_milestone"
    if _TIME_SENSITIVE_RE.search(s):
        return "current_affairs"
    if _HISTORICAL_RE.search(s):
        return "historical_date"
    if _GEOGRAPHY_RE.search(s):
        return "geographic_relation"
    if _SCIENCE_RE.search(s):
        return "scientific_principle"
    if _NEGATION_CLAIM_RE.search(s):
        return "negative_claim"
    return "general_factual"

_CONDITION_PATTERNS = [
    (
        re.compile(r"\b(?:water|h2o)\s+boils?\s+at\s+100\b", re.IGNORECASE),
        "Boiling point depends on atmospheric pressure (100°C applies at standard sea-level pressure, 1 atm).",
    ),
    (
        re.compile(r"\b(?:water|h2o)\s+freezes?\s+at\s+0\b", re.IGNORECASE),
        "Freezing point depends on pressure and purity (0°C applies to pure water at standard pressure).",
    ),
]


def analyze_user_input(raw_text: Optional[str], *, is_full_article: bool = False) -> InputAnalysisResult:
    """
    Classify raw user input before evidence retrieval.
    For full articles (multi-paragraph web pages), extracts atomic claims directly.
    For user-entered text / short selections, checks completeness and intent first.
    """
    text = normalize_claim_text(raw_text)
    if not text:
        return InputAnalysisResult(
            input_type="INCOMPLETE",
            should_verify=False,
            user_status="Incomplete Statement",
            message="Please enter a complete factual statement to verify.",
        )

    # Full article mode bypasses single-utterance greeting/incomplete checks
    if is_full_article:
        claims = extract_claims_from_selection(text)
        return InputAnalysisResult(
            input_type="MULTIPLE_CLAIMS" if len(claims) > 1 else "COMPLETE_CLAIM",
            should_verify=len(claims) > 0,
            user_status="Supported" if claims else "Incomplete Statement",
            message="",
            extracted_claims=claims,
        )

    # 1. Greeting
    if _GREETING_RE.match(text):
        return InputAnalysisResult(
            input_type="GREETING",
            should_verify=False,
            user_status="Needs Clarification",
            message="Hello! Paste a factual statement or open an article, and I will check it against reliable sources.",
        )

    # 2. Question (ends with '?' or starts with interrogative + verb without quotes)
    if text.endswith("?") or (
        _QUESTION_START_RE.match(text) and len(text.split()) <= 18 and not text.endswith(".")
    ):
        # Distinguish "Is X Y?" vs "What is X?"
        return InputAnalysisResult(
            input_type="QUESTION",
            should_verify=False,
            user_status="Question / Information Request",
            message="This looks like a question rather than a factual claim. Rephrase it as a statement (for example, 'Alexander Graham Bell invented the telephone.') to verify it.",
        )

    # 3. Command / Instruction
    if _COMMAND_RE.match(text):
        return InputAnalysisResult(
            input_type="COMMAND",
            should_verify=False,
            user_status="Needs Clarification",
            message="This looks like an instruction or request. Please provide a specific factual statement you would like verified.",
        )

    # 4. Hypothetical
    if _HYPOTHETICAL_RE.match(text):
        return InputAnalysisResult(
            input_type="HYPOTHETICAL",
            should_verify=False,
            user_status="Needs Clarification",
            message="This is a hypothetical scenario rather than an established factual claim, so it cannot be verified as true or false.",
        )

    # 5. Opinion / Subjective statement (only if no multi-sentence factual body)
    if _SUBJECTIVE_RE.search(text) and not re.search(r"\b(?:according\s+to|reported|study|survey|data)\b", text, re.IGNORECASE):
        return InputAnalysisResult(
            input_type="OPINION",
            should_verify=False,
            user_status="Opinion / Not Objectively Verifiable",
            message="This statement expresses a subjective opinion or value judgment, which cannot be objectively verified as true or false.",
        )

    # 6. Prediction / Future statement
    if _PREDICTION_RE.search(text) and not re.search(r"\b(?:announced|scheduled|planned|signed|confirmed\s+for)\b", text, re.IGNORECASE):
        return InputAnalysisResult(
            input_type="PREDICTION",
            should_verify=False,
            user_status="Insufficient Evidence",
            message="This is a prediction about a future event. Future outcomes cannot be definitively verified in advance.",
        )

    # 7. Multi-claim / atomic extraction check
    claims = extract_claims_from_selection(text)
    if len(claims) > 1:
        return InputAnalysisResult(
            input_type="MULTIPLE_CLAIMS",
            should_verify=True,
            user_status="Supported",
            message="",
            extracted_claims=claims,
            is_time_sensitive=bool(_TIME_SENSITIVE_RE.search(text)),
        )

    # Single-utterance completeness checks
    single = claims[0] if claims else text
    stripped_no_punct = single.rstrip(".!?,;:").strip()
    words = stripped_no_punct.split()

    # 8. Incomplete statement: ends with dangling preposition, auxiliary, article, or conjunction
    if _TRAILING_INCOMPLETE_RE.search(stripped_no_punct):
        return InputAnalysisResult(
            input_type="INCOMPLETE",
            should_verify=False,
            user_status="Incomplete Statement",
            message=f'"{single}" appears incomplete. Please finish the statement (for example, add the missing date, object, or outcome).',
        )

    # 9. Topic / keyword phrase (no finite verb or math equality, or < 3 words without verb/math)
    has_verb = bool(_VERB_HINT_RE.search(stripped_no_punct)) or bool(
        "=" in stripped_no_punct and re.search(r"\d", stripped_no_punct)
    )
    if not has_verb or len(words) < 3:
        return InputAnalysisResult(
            input_type="TOPIC_KEYWORD",
            should_verify=False,
            user_status="Needs Clarification",
            message=f'"{single}" looks like a topic or keyword rather than a complete factual claim. Enter a full statement about it to verify.',
        )

    # 10. Ambiguous pronoun reference or bare unitless measurement without context
    if (
        (_AMBIGUOUS_PRONOUN_START_RE.match(stripped_no_punct) and len(words) <= 9)
        or _AMBIGUOUS_BARE_TEMP_RE.match(stripped_no_punct)
    ):
        return InputAnalysisResult(
            input_type="AMBIGUOUS",
            should_verify=False,
            user_status="Needs Clarification",
            message="This statement is ambiguous or missing units/context (such as who, where, or °C/°F). Please clarify before verifying.",
        )

    # 11. Complete factual claim!
    conds = [msg for pat, msg in _CONDITION_PATTERNS if pat.search(single)]
    return InputAnalysisResult(
        input_type="COMPLETE_CLAIM",
        should_verify=True,
        user_status="Supported",
        message="",
        extracted_claims=[single],
        requires_context_conditions=conds,
        is_time_sensitive=bool(_TIME_SENSITIVE_RE.search(single)),
        claim_type=detect_claim_type(single),
    )
