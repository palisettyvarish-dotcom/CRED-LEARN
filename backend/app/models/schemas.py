"""
TruthGuard AI - Pydantic Data Models & Schemas
"""
from typing import List, Optional, Literal, Union, Dict
from pydantic import BaseModel, Field

ClaimClassification = Literal[
    "Supported by evidence",
    "Contradicted by evidence",
    "Partially supported",
    "Misleading or missing context",
    "Unverified / insufficient evidence"
]

HeadlineStance = Literal[
    "Consistent",
    "Exaggerated",
    "Contradicted",
    "Misleading"
]

EvidenceStance = Literal["SUPPORTS", "CONTRADICTS", "CONTEXT", "NEUTRAL"]
ConfidenceLevel = Literal["high", "medium", "low"]

class EvidenceItem(BaseModel):
    source_name: str = Field(..., description="Name of the publisher or entity (e.g., Reuters, NASA, Snopes)")
    source_url: str = Field(..., description="Direct URL to the evidence or corroborating article")
    published_date: Optional[str] = Field(None, description="Publication date of the evidence source if known")
    snippet: str = Field(..., description="Verbatim or close quotation from the source")
    stance: EvidenceStance = Field(..., description="Whether this source supports, contradicts, or provides context")
    reliability_tier: str = Field("standard", description="e.g., 'primary_source', 'established_press', 'fact_checker', 'peer_reviewed'")
    divergence_notes: Optional[str] = Field(None, description="Important nuances or differences compared to the claim")

class ClaimAnalysis(BaseModel):
    claim_id: str = Field(..., description="Unique claim identifier, e.g., 'c1'")
    claim_text: str = Field(..., description="Atomic, testable factual claim extracted from article")
    category: str = Field("factual", description="Category: science, health, politics, business, statistics, general")
    classification: ClaimClassification = Field(..., description="Strict verification classification")
    student_status: Optional[str] = Field(None, description="Student-friendly outcome label")
    input_type: Optional[str] = Field(None, description="Detected input category")
    deberta_verdict: Optional[Literal["SUPPORTED", "REFUTED", "NOT_ENOUGH_INFO"]] = Field(
        None, description="Canonical DeBERTa NLI verdict"
    )
    verdict: Optional[Literal["SUPPORTED", "REFUTED", "UNVERIFIED", "CONFLICTING"]] = Field(
        None, description="Normalized 4-way verification outcome"
    )
    claim_type: Optional[str] = Field(None, description="Detected factual claim type")
    explanation: str = Field(..., description="Evidence-grounded rationale for classification")
    gemini_explanation: Optional[str] = Field(
        None, description="Student-friendly Gemini explanation grounded in retrieved evidence"
    )
    confidence: ConfidenceLevel = Field("medium", description="AI assessment confidence based on evidence quality")
    supporting_evidence: List[EvidenceItem] = Field(default_factory=list, description="Independent supporting sources")
    contradicting_evidence: List[EvidenceItem] = Field(default_factory=list, description="Independent contradicting sources")
    contextual_evidence: List[EvidenceItem] = Field(default_factory=list, description="Topically relevant contextual or background sources")
    missing_context: Optional[str] = Field(None, description="Crucial context omitted by this claim")

class HeadlineAnalysis(BaseModel):
    headline_text: str
    is_misleading: bool
    sensationalism_score: int = Field(..., ge=0, le=100, description="0=completely neutral/objective, 100=extreme clickbait/outrage")
    emotional_tone: str = Field(..., description="e.g., 'Neutral / Informative', 'Outrage-Inducing', 'Sensationalist', 'Alarmist'")
    headline_vs_content_stance: HeadlineStance = Field(..., description="Does headline match the content?")
    explanation: str = Field(..., description="Specific analysis of why headline matches or misrepresents the content")
    flags: List[str] = Field(default_factory=list, description="Specific triggers like 'All-caps urgency', 'Exaggerated causation', 'Missing qualifiers'")

class SourceTransparency(BaseModel):
    domain: str
    publisher_type: str = Field(..., description="e.g., 'Major News Organization', 'Independent Blog', 'Known Satire', 'Academic Institution', 'Unknown'")
    domain_trust_indicator: str = Field(..., description="e.g., 'Established Track Record', 'Special Interest / Partisan', 'Self-Published / Unknown', 'Verified Scientific'")
    is_known_fact_checker: bool = False
    is_known_satire: bool = False
    has_author_byline: bool
    author_name: Optional[str] = None
    has_publication_date: bool
    publication_date: Optional[str] = None
    citations_count: int = Field(0, description="Number of references or outbound citations found in article")
    external_links_count: int = 0
    corroboration_status: str = Field(..., description="Whether claims are corroborated across independent publishers")
    transparency_notes: List[str] = Field(default_factory=list, description="Key observations regarding source transparency")

class ArticleSummary(BaseModel):
    tldr: str = Field(..., description="Objective plain-language summary of what the article actually says")
    main_factual_claims: List[str] = Field(default_factory=list, description="The primary claims made in the text")
    important_missing_context: List[str] = Field(default_factory=list, description="Crucial background information the reader needs")
    verified_elements: List[str] = Field(default_factory=list, description="Factual claims backed by credible evidence")
    uncertain_or_disputed: List[str] = Field(default_factory=list, description="Claims that remain unverified, disputed, or contradicted")

class TruthGuardReport(BaseModel):
    article_title: str
    source_url: str
    domain: str
    author: Optional[str] = None
    published_date: Optional[str] = None
    overall_evidence_assessment: Literal[
        "Strong Evidence Support",
        "Partially Supported with Context Needed",
        "Significant Misinformation Detected",
        "Unverified / Insufficient Evidence"
    ]
    assessment_summary: str = Field(..., description="High-level narrative of the findings without a misleading single truth score")
    has_warning: bool
    warning_reason: Optional[str] = None
    warning_affected_claims: List[str] = Field(default_factory=list)
    claims: List[ClaimAnalysis]
    headline_analysis: HeadlineAnalysis
    source_transparency: SourceTransparency
    summary: ArticleSummary
    is_demo_mode: bool = False
    engine: str = "TruthGuard AI Engine"
    analyzed_at: str

class AnalyzeRequest(BaseModel):
    url: str
    title: str
    content: str
    author: Optional[str] = None
    published_date: Optional[str] = None
    selected_text: Optional[str] = None
    force_refresh: bool = False
    gemini_api_key: Optional[str] = None

class AnalyzeClaimRequest(BaseModel):
    claim_text: str
    context_url: Optional[str] = None
    article_title: Optional[str] = None
    gemini_api_key: Optional[str] = None


class GeminiEvidenceItem(BaseModel):
    model_config = {"extra": "ignore"}
    source_name: Optional[str] = "Source"
    source_url: Optional[str] = ""
    published_date: Optional[str] = None
    snippet: Optional[str] = ""
    stance: Optional[str] = "CONTEXT"
    reliability_tier: Optional[str] = "standard"
    divergence_notes: Optional[str] = None


class GeminiContextRequest(BaseModel):
    claim: str = Field(..., min_length=3, max_length=1000)
    verdict: Literal["SUPPORTED", "REFUTED", "NOT_ENOUGH_INFO"] = "NOT_ENOUGH_INFO"
    confidence: Union[str, float, int] = "medium"
    evidence: List[GeminiEvidenceItem] = Field(default_factory=list, max_length=25)


class GeminiAskRequest(GeminiContextRequest):
    question: str = Field(..., min_length=2, max_length=500)
    history: List[Dict[str, str]] = Field(default_factory=list, max_length=12)
