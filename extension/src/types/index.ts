/**
 * TruthGuard AI - Extension Type Definitions
 */

export type ClaimClassification =
  | 'Supported by evidence'
  | 'Contradicted by evidence'
  | 'Partially supported'
  | 'Misleading or missing context'
  | 'Unverified / insufficient evidence';

export type HeadlineStance = 'Consistent' | 'Exaggerated' | 'Contradicted' | 'Misleading';
export type EvidenceStance = 'SUPPORTS' | 'CONTRADICTS' | 'CONTEXT' | 'NEUTRAL';
export type ConfidenceLevel = 'high' | 'medium' | 'low';

export interface EvidenceItem {
  source_name: string;
  source_url: string;
  published_date?: string | null;
  snippet: string;
  stance: EvidenceStance;
  reliability_tier: string;
  divergence_notes?: string | null;
}

export type DebertaVerdict = 'SUPPORTED' | 'REFUTED' | 'NOT_ENOUGH_INFO';

export interface QuizQuestion {
  question: string;
  options: string[];
  correct_index: number;
  explanation: string;
}

export interface ClaimAnalysis {
  claim_id: string;
  claim_text: string;
  category: string;
  classification: ClaimClassification;
  student_status?: string | null;
  input_type?: string | null;
  deberta_verdict?: DebertaVerdict | null;
  verdict?: 'SUPPORTED' | 'REFUTED' | 'UNVERIFIED' | 'CONFLICTING' | null;
  claim_type?: string | null;
  explanation: string;
  gemini_explanation?: string | null;
  confidence: ConfidenceLevel;
  supporting_evidence: EvidenceItem[];
  contradicting_evidence: EvidenceItem[];
  contextual_evidence?: EvidenceItem[];
  missing_context?: string | null;
}

export interface HeadlineAnalysis {
  headline_text: string;
  is_misleading: boolean;
  sensationalism_score: number;
  emotional_tone: string;
  headline_vs_content_stance: HeadlineStance;
  explanation: string;
  flags: string[];
}

export interface SourceTransparency {
  domain: string;
  publisher_type: string;
  domain_trust_indicator: string;
  is_known_fact_checker: boolean;
  is_known_satire: boolean;
  has_author_byline: boolean;
  author_name?: string | null;
  has_publication_date: boolean;
  publication_date?: string | null;
  citations_count: number;
  external_links_count: number;
  corroboration_status: string;
  transparency_notes: string[];
}

export interface ArticleSummary {
  tldr: string;
  main_factual_claims: string[];
  important_missing_context: string[];
  verified_elements: string[];
  uncertain_or_disputed: string[];
}

export interface TruthGuardReport {
  article_title: string;
  source_url: string;
  domain: string;
  author?: string | null;
  published_date?: string | null;
  overall_evidence_assessment:
    | 'Strong Evidence Support'
    | 'Partially Supported with Context Needed'
    | 'Significant Misinformation Detected'
    | 'Unverified / Insufficient Evidence';
  assessment_summary: string;
  has_warning: boolean;
  warning_reason?: string | null;
  warning_affected_claims: string[];
  claims: ClaimAnalysis[];
  headline_analysis: HeadlineAnalysis;
  source_transparency: SourceTransparency;
  summary: ArticleSummary;
  is_demo_mode: boolean;
  engine: string;
  analyzed_at: string;
}

export interface ExtractedPageContent {
  url: string;
  title: string;
  author?: string | null;
  published_date?: string | null;
  content: string;
  selectedText?: string | null;
  isLikelyArticle: boolean;
}

export interface DemoItem {
  id: string;
  label: string;
  type: string;
  title: string;
}
