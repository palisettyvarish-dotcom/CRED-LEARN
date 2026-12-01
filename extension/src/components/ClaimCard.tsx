import React, { useState, useEffect } from 'react';
import {
  CheckCircle2,
  XCircle,
  ExternalLink,
  ChevronDown,
  Calendar,
  BookOpen,
  Sparkles,
  MessageCircleQuestion,
  BookOpenCheck,
  HelpCircle,
  Send,
  Loader2,
} from 'lucide-react';
import { ClaimAnalysis, ClaimClassification, DebertaVerdict, QuizQuestion } from '../types';
import {
  explainWithGemini,
  askCredLearn,
  simplifyTopicWithGemini,
  generateQuizWithGemini,
} from '../services/api';

interface ClaimCardProps {
  claim: ClaimAnalysis;
  index: number;
}

const isSafeHttpUrl = (url?: string | null): boolean =>
  Boolean(url && /^https?:\/\//i.test(url.trim()));

const formatMathText = (text: string): string =>
  text
    .replace(/\^2\b/g, '²')
    .replace(/\^3\b/g, '³')
    .replace(/sqrt\(([^)]+)\)/gi, '√($1)')
    .replace(/<=/g, '≤')
    .replace(/>=/g, '≥')
    .replace(/!=/g, '≠')
    .replace(/\+-/g, '±');

export const ClaimCard: React.FC<ClaimCardProps> = ({ claim, index }) => {
  const [expanded, setExpanded] = useState(false);

  // Student-facing AI learning assistant state
  const [geminiExpl, setGeminiExpl] = useState<string | null>(claim.gemini_explanation || null);
  const [simplifiedText, setSimplifiedText] = useState<string | null>(null);
  const [quizQuestions, setQuizQuestions] = useState<QuizQuestion[] | null>(null);
  const [selectedAnswers, setSelectedAnswers] = useState<Record<number, number>>({});
  const [askInput, setAskInput] = useState('');
  const [chatHistory, setChatHistory] = useState<Array<{ role: 'user' | 'assistant'; text: string }>>([]);
  const [showAskBox, setShowAskBox] = useState(false);
  const [loadingAction, setLoadingAction] = useState<'explain' | 'simplify' | 'quiz' | 'ask' | null>(null);
  const [geminiError, setGeminiError] = useState<string | null>(null);

  // Reset per-claim interactive state if claim changes
  useEffect(() => {
    setExpanded(false);
    setGeminiExpl(claim.gemini_explanation || null);
    setSimplifiedText(null);
    setQuizQuestions(null);
    setSelectedAnswers({});
    setAskInput('');
    setChatHistory([]);
    setShowAskBox(false);
    setLoadingAction(null);
    setGeminiError(null);
  }, [claim.claim_text, claim.gemini_explanation]);

  // Internal verdict preserved for backend grounding only (not shown as raw ML label)
  const resolvedVerdict: DebertaVerdict =
    claim.deberta_verdict ||
    (claim as any).verdict ||
    (claim.classification === 'Supported by evidence'
      ? 'SUPPORTED'
      : claim.classification === 'Contradicted by evidence'
      ? 'REFUTED'
      : 'NOT_ENOUGH_INFO');

  const contextualEvidence = claim.contextual_evidence || [];
  const allEvidence = [
    ...claim.supporting_evidence.map((e) => ({ ...e, stance: e.stance || ('SUPPORTS' as const) })),
    ...claim.contradicting_evidence.map((e) => ({ ...e, stance: e.stance || ('CONTRADICTS' as const) })),
    ...contextualEvidence.map((e) => ({ ...e, stance: e.stance || ('CONTEXT' as const) })),
  ];
  const confidenceStr = String(claim.confidence ?? 'medium');

  const handleExplain = async () => {
    if (loadingAction !== null) return;
    setLoadingAction('explain');
    setGeminiError(null);
    const res = await explainWithGemini({
      claim: claim.claim_text,
      verdict: resolvedVerdict,
      confidence: confidenceStr,
      evidence: allEvidence,
    });
    setLoadingAction(null);
    if (res.ok && res.explanation) {
      setGeminiExpl(res.explanation);
    } else {
      setGeminiError(res.error || 'Could not generate an explanation right now.');
    }
  };

  const handleSimplify = async () => {
    if (loadingAction !== null) return;
    setLoadingAction('simplify');
    setGeminiError(null);
    const res = await simplifyTopicWithGemini({
      claim: claim.claim_text,
      verdict: resolvedVerdict,
      confidence: confidenceStr,
      evidence: allEvidence,
    });
    setLoadingAction(null);
    if (res.ok && res.simplified_explanation) {
      setSimplifiedText(res.simplified_explanation);
    } else {
      setGeminiError(res.error || 'Could not simplify this topic right now.');
    }
  };

  const handleQuiz = async () => {
    if (loadingAction !== null) return;
    setLoadingAction('quiz');
    setGeminiError(null);
    setSelectedAnswers({});
    const res = await generateQuizWithGemini({
      claim: claim.claim_text,
      verdict: resolvedVerdict,
      confidence: confidenceStr,
      evidence: allEvidence,
    });
    setLoadingAction(null);
    if (res.ok && res.questions) {
      setQuizQuestions(res.questions);
    } else {
      setGeminiError(res.error || 'Could not generate a quiz right now.');
    }
  };

  const handleAsk = async (questionText?: string) => {
    if (loadingAction !== null) return;
    const q = (questionText ?? askInput).trim();
    if (q.length < 2) return;
    setLoadingAction('ask');
    setGeminiError(null);
    const priorHistory = chatHistory;
    const res = await askCredLearn({
      claim: claim.claim_text,
      verdict: resolvedVerdict,
      confidence: confidenceStr,
      evidence: allEvidence,
      question: q,
      history: priorHistory,
    });
    setLoadingAction(null);
    if (res.ok && res.answer) {
      setChatHistory((prev) => [
        ...prev,
        { role: 'user', text: q },
        { role: 'assistant', text: res.answer! },
      ]);
      if (!questionText) setAskInput('');
    } else {
      setGeminiError(res.error || 'Could not answer that question right now.');
    }
  };

  const getStudentBadge = (classification: ClaimClassification) => {
    switch (classification) {
      case 'Supported by evidence':
        return {
          label: 'Verified',
          pillBg: 'bg-emerald-500/15 text-emerald-800 dark:text-emerald-200 border-emerald-500/35',
          dotBg: 'bg-emerald-500',
          summaryHint: 'Supported by credible sources. Click Explain for a simple breakdown.',
        };
      case 'Contradicted by evidence':
        return {
          label: 'Needs Correction',
          pillBg: 'bg-rose-500/15 text-rose-800 dark:text-rose-200 border-rose-500/35',
          dotBg: 'bg-rose-500',
          summaryHint: 'Sources disagree with this statement. Click Explain to see the accurate facts.',
        };
      case 'Partially supported':
      case 'Misleading or missing context':
        return {
          label: 'Needs Context',
          pillBg: 'bg-amber-500/15 text-amber-900 dark:text-amber-200 border-amber-500/35',
          dotBg: 'bg-amber-500',
          summaryHint: 'Important context is missing here. Click Explain for the full picture.',
        };
      case 'Unverified / insufficient evidence':
      default:
        return {
          label: 'Needs More Info',
          pillBg: 'bg-slate-500/15 text-slate-800 dark:text-slate-200 border-slate-400/35',
          dotBg: 'bg-slate-500',
          summaryHint: 'Not enough reliable evidence yet. Click Explain or Ask CredLearn to explore.',
        };
    }
  };

  const badge = getStudentBadge(claim.classification);
  const nonVerifiableInputs = new Set([
    'INCOMPLETE',
    'TOPIC_KEYWORD',
    'AMBIGUOUS',
    'QUESTION',
    'OPINION',
    'PREDICTION',
    'HYPOTHETICAL',
    'COMMAND',
    'GREETING',
  ]);
  const isNonVerifiable = !!(claim.input_type && nonVerifiableInputs.has(claim.input_type));
  const displayBadgeLabel = isNonVerifiable && claim.student_status ? claim.student_status : badge.label;
  const displayHint = isNonVerifiable ? claim.explanation : badge.summaryHint;
  const totalEvidence = allEvidence.length;

  // Split "In short:" takeaway cleanly if present in Gemini explanation
  const renderExplanation = (text: string) => {
    const formatted = formatMathText(text);
    const marker = /\n\s*In short:\s*/i;
    const parts = formatted.split(marker);
    if (parts.length === 2) {
      return (
        <div className="space-y-2">
          <p className="text-xs text-slate-800 dark:text-slate-100 leading-relaxed whitespace-pre-line">
            {parts[0].trim()}
          </p>
          <div className="px-2.5 py-2 rounded-xl bg-teal-500/12 border border-teal-500/25 text-xs text-teal-950 dark:text-teal-100 leading-relaxed">
            <span className="font-bold">In short: </span>
            {parts[1].trim()}
          </div>
        </div>
      );
    }
    return (
      <p className="text-xs text-slate-800 dark:text-slate-100 leading-relaxed whitespace-pre-line">
        {formatted}
      </p>
    );
  };

  return (
    <div className="glass-card glass-card-interactive rounded-2xl p-4 mb-3.5">
      {/* Top Header: Claim Index, Category, Student-Friendly Status Pill */}
      <div className="flex items-center justify-between gap-2 mb-2.5">
        <div className="flex items-center space-x-2">
          <span className="w-5 h-5 rounded-full glass-subcard text-slate-700 dark:text-slate-200 text-[10px] font-bold flex items-center justify-center">
            {index + 1}
          </span>
          <span className="text-[10px] uppercase font-bold tracking-wider text-slate-500 dark:text-slate-400">
            {claim.category}
          </span>
        </div>

        <div
          className={`flex items-center space-x-1.5 px-2.5 py-0.5 rounded-full border text-[10px] font-bold ${badge.pillBg}`}
        >
          <span className={`w-1.5 h-1.5 rounded-full ${badge.dotBg}`} />
          <span>{displayBadgeLabel}</span>
        </div>
      </div>

      {/* Original Claim Statement */}
      <h3 className="text-[13px] font-bold text-slate-900 dark:text-white leading-snug mb-3">
        "{claim.claim_text}"
      </h3>

      {/* Main Focus: Student-Friendly AI Explanation Card */}
      {geminiExpl ? (
        <div className="p-3.5 rounded-xl bg-cyan-500/10 border border-cyan-500/25 mb-3 animate-fadeIn">
          <div className="flex items-center space-x-1.5 font-bold text-[11px] text-cyan-900 dark:text-cyan-200 mb-1.5">
            <Sparkles className="w-3.5 h-3.5 text-cyan-600 dark:text-cyan-400" />
            <span>CredLearn Explanation</span>
          </div>
          {renderExplanation(geminiExpl)}
        </div>
      ) : (
        <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed mb-3">
          {displayHint}
        </p>
      )}

      {/* 4 Study Action Buttons */}
      <div className="flex flex-wrap items-center gap-1.5 mb-3">
        <button
          onClick={handleExplain}
          disabled={loadingAction !== null}
          className="tactile inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-xl bg-cyan-500/15 hover:bg-cyan-500/25 border border-cyan-500/30 text-[11px] font-semibold text-cyan-900 dark:text-cyan-200 disabled:opacity-50"
        >
          {loadingAction === 'explain' ? (
            <Loader2 className="w-3 h-3 animate-spin" />
          ) : (
            <Sparkles className="w-3 h-3 text-cyan-600 dark:text-cyan-400" />
          )}
          <span>Explain</span>
        </button>

        <button
          onClick={handleSimplify}
          disabled={loadingAction !== null}
          className="tactile inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-xl glass-subcard hover:border-teal-400/60 text-[11px] font-semibold text-teal-800 dark:text-teal-200 disabled:opacity-50"
        >
          {loadingAction === 'simplify' ? (
            <Loader2 className="w-3 h-3 animate-spin" />
          ) : (
            <BookOpenCheck className="w-3 h-3 text-teal-500" />
          )}
          <span>Simplify Topic</span>
        </button>

        <button
          onClick={handleQuiz}
          disabled={loadingAction !== null}
          className="tactile inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-xl glass-subcard hover:border-emerald-400/60 text-[11px] font-semibold text-emerald-800 dark:text-emerald-200 disabled:opacity-50"
        >
          {loadingAction === 'quiz' ? (
            <Loader2 className="w-3 h-3 animate-spin" />
          ) : (
            <HelpCircle className="w-3 h-3 text-emerald-500" />
          )}
          <span>Generate Quiz</span>
        </button>

        <button
          onClick={() => setShowAskBox(!showAskBox)}
          className={`tactile inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-xl glass-subcard text-[11px] font-semibold ${
            showAskBox
              ? 'border-cyan-500/60 text-cyan-900 dark:text-cyan-100'
              : 'text-slate-700 dark:text-slate-200 hover:border-cyan-400/60'
          }`}
        >
          <MessageCircleQuestion className="w-3 h-3 text-cyan-500" />
          <span>Ask CredLearn</span>
        </button>
      </div>

      {/* Error Notice */}
      {geminiError && (
        <div className="p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-800 dark:text-rose-200 text-[11px] mb-3 animate-fadeIn">
          {geminiError}
        </div>
      )}

      {/* Simplified Topic Card */}
      {simplifiedText && (
        <div className="p-3.5 rounded-xl bg-teal-500/10 border border-teal-500/25 text-xs text-slate-800 dark:text-slate-200 mb-3 animate-fadeIn">
          <div className="flex items-center space-x-1.5 font-bold text-[11px] text-teal-900 dark:text-teal-200 mb-1.5">
            <BookOpenCheck className="w-3.5 h-3.5 text-teal-600 dark:text-teal-400" />
            <span>Simplified for Beginners</span>
          </div>
          <p className="text-xs leading-relaxed whitespace-pre-line">{simplifiedText}</p>
        </div>
      )}

      {/* Ask CredLearn Conversation Box */}
      {showAskBox && (
        <div className="p-3 rounded-xl glass-subcard mb-3 space-y-2.5 animate-fadeIn">
          <div className="text-[11px] font-bold text-slate-900 dark:text-white flex items-center space-x-1.5">
            <MessageCircleQuestion className="w-3.5 h-3.5 text-cyan-600 dark:text-cyan-400" />
            <span>Ask CredLearn</span>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {['Explain the evidence', 'Why is this verdict given?', 'What is the correct fact?', 'Give a simple example'].map(
              (chip) => (
                <button
                  key={chip}
                  type="button"
                  onClick={() => handleAsk(chip)}
                  disabled={loadingAction !== null}
                  className="tactile text-[10px] px-2.5 py-1 rounded-full glass-card text-slate-700 dark:text-slate-200 hover:border-cyan-400/50"
                >
                  {chip}
                </button>
              )
            )}
          </div>

          {chatHistory.length > 0 && (
            <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
              {chatHistory.map((turn, tIdx) => (
                <div
                  key={tIdx}
                  className={`p-2.5 rounded-xl text-[11px] leading-relaxed whitespace-pre-line ${
                    turn.role === 'user'
                      ? 'bg-slate-500/15 text-slate-900 dark:text-white ml-6 font-medium'
                      : 'bg-cyan-500/10 border border-cyan-500/25 text-slate-800 dark:text-slate-200 mr-2'
                  }`}
                >
                  {turn.text}
                </div>
              ))}
            </div>
          )}

          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleAsk();
            }}
            className="flex space-x-1.5"
          >
            <input
              type="text"
              value={askInput}
              onChange={(e) => setAskInput(e.target.value)}
              placeholder="Ask a follow-up question..."
              className="flex-1 text-[11px] px-2.5 py-1.5 rounded-xl glass-card text-slate-900 dark:text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-cyan-400/50"
            />
            <button
              type="submit"
              disabled={loadingAction !== null || askInput.trim().length < 2}
              className="tactile px-2.5 py-1.5 rounded-xl bg-gradient-to-r from-cyan-600 to-teal-600 text-white text-[11px] font-semibold disabled:opacity-50"
              aria-label="Send question"
            >
              {loadingAction === 'ask' ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <Send className="w-3.5 h-3.5" />
              )}
            </button>
          </form>
        </div>
      )}

      {/* Interactive Quiz Card */}
      {quizQuestions && quizQuestions.length > 0 && (
        <div className="p-3.5 rounded-xl glass-subcard mb-3 space-y-3 animate-fadeIn">
          <div className="text-[11px] font-bold text-emerald-900 dark:text-emerald-200 flex items-center space-x-1.5">
            <HelpCircle className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
            <span>Quick Check Quiz ({quizQuestions.length} Questions)</span>
          </div>

          {quizQuestions.map((q, qIdx) => {
            const picked = selectedAnswers[qIdx];
            const hasAnswered = picked !== undefined;
            return (
              <div
                key={qIdx}
                className="space-y-1.5 pt-2.5 border-t border-slate-200/50 dark:border-white/10 first:border-t-0 first:pt-0"
              >
                <div className="text-xs font-semibold text-slate-900 dark:text-white">
                  {qIdx + 1}. {q.question}
                </div>
                <div className="space-y-1">
                  {q.options.map((opt, oIdx) => {
                    const isCorrect = oIdx === q.correct_index;
                    const isPicked = picked === oIdx;
                    let optClass =
                      'glass-card text-slate-800 dark:text-slate-200 hover:border-cyan-400/50';
                    if (hasAnswered) {
                      if (isCorrect) {
                        optClass =
                          'bg-emerald-500/20 border-emerald-500/50 text-emerald-950 dark:text-emerald-100 font-semibold';
                      } else if (isPicked) {
                        optClass =
                          'bg-rose-500/20 border-rose-500/50 text-rose-950 dark:text-rose-100';
                      }
                    }
                    return (
                      <button
                        key={oIdx}
                        type="button"
                        onClick={() => setSelectedAnswers((prev) => ({ ...prev, [qIdx]: oIdx }))}
                        className={`tactile w-full text-left text-[11px] px-2.5 py-1.5 rounded-lg border transition ${optClass}`}
                      >
                        {opt}
                      </button>
                    );
                  })}
                </div>
                {hasAnswered && q.explanation && (
                  <p className="text-[11px] text-slate-600 dark:text-slate-300 italic pt-0.5">
                    {q.explanation}
                  </p>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Separate Collapsible Sources & Evidence Section */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="tactile w-full flex items-center justify-between pt-2.5 border-t border-slate-200/60 dark:border-white/10 text-xs text-cyan-700 dark:text-cyan-300 hover:text-cyan-900 dark:hover:text-cyan-200 font-semibold"
      >
        <span className="flex items-center space-x-1.5">
          <BookOpen className="w-3.5 h-3.5" />
          <span>
            {totalEvidence > 0
              ? `View Sources & Evidence (${totalEvidence})`
              : 'View Sources & Evidence'}
          </span>
        </span>
        <ChevronDown
          className={`w-3.5 h-3.5 transition-transform duration-200 ${expanded ? 'rotate-180' : ''}`}
        />
      </button>

      <div className="accordion-grid" data-open={expanded}>
        <div className="accordion-inner">
          <div className="mt-3 pt-3 border-t border-slate-200/60 dark:border-white/10 space-y-3">
            {/* Supporting Sources */}
            {claim.supporting_evidence.length > 0 && (
              <div>
                <div className="flex items-center space-x-1.5 text-emerald-800 dark:text-emerald-300 text-[11px] font-bold mb-2">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Supporting Sources ({claim.supporting_evidence.length})</span>
                </div>
                <div className="space-y-2">
                  {claim.supporting_evidence.map((ev, idx) => (
                    <div
                      key={idx}
                      className="p-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/25 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2 mb-1">
                        {isSafeHttpUrl(ev.source_url) ? (
                          <a
                            href={ev.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="font-bold text-emerald-900 dark:text-emerald-200 hover:underline flex items-center space-x-1"
                          >
                            <span>{ev.source_name}</span>
                            <ExternalLink className="w-2.5 h-2.5 shrink-0" />
                          </a>
                        ) : (
                          <span className="font-bold text-emerald-900 dark:text-emerald-200">
                            {ev.source_name}
                          </span>
                        )}
                        {ev.published_date && (
                          <span className="text-[10px] text-slate-600 dark:text-slate-400 flex items-center space-x-0.5 shrink-0">
                            <Calendar className="w-2.5 h-2.5" />
                            <span>{ev.published_date}</span>
                          </span>
                        )}
                      </div>
                      <blockquote className="italic text-slate-800 dark:text-slate-200 border-l-2 border-emerald-500 pl-2 my-1 text-[11px]">
                        "{ev.snippet}"
                      </blockquote>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Contradicting Sources (Genuine conflicts only) */}
            {claim.contradicting_evidence.length > 0 && (
              <div>
                <div className="flex items-center space-x-1.5 text-rose-800 dark:text-rose-300 text-[11px] font-bold mb-2">
                  <XCircle className="w-3.5 h-3.5" />
                  <span>Contradicting Sources ({claim.contradicting_evidence.length})</span>
                </div>
                <div className="space-y-2">
                  {claim.contradicting_evidence.map((ev, idx) => (
                    <div
                      key={idx}
                      className="p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/25 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2 mb-1">
                        {isSafeHttpUrl(ev.source_url) ? (
                          <a
                            href={ev.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="font-bold text-rose-900 dark:text-rose-200 hover:underline flex items-center space-x-1"
                          >
                            <span>{ev.source_name}</span>
                            <ExternalLink className="w-2.5 h-2.5 shrink-0" />
                          </a>
                        ) : (
                          <span className="font-bold text-rose-900 dark:text-rose-200">
                            {ev.source_name}
                          </span>
                        )}
                        {ev.published_date && (
                          <span className="text-[10px] text-slate-600 dark:text-slate-400 flex items-center space-x-0.5 shrink-0">
                            <Calendar className="w-2.5 h-2.5" />
                            <span>{ev.published_date}</span>
                          </span>
                        )}
                      </div>
                      <blockquote className="italic text-slate-800 dark:text-slate-200 border-l-2 border-rose-500 pl-2 my-1 text-[11px]">
                        "{ev.snippet}"
                      </blockquote>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Contextual / Background Sources */}
            {contextualEvidence.length > 0 && (
              <div>
                <div className="flex items-center space-x-1.5 text-sky-800 dark:text-sky-300 text-[11px] font-bold mb-2">
                  <BookOpen className="w-3.5 h-3.5" />
                  <span>Contextual Sources ({contextualEvidence.length})</span>
                </div>
                <div className="space-y-2">
                  {contextualEvidence.map((ev, idx) => (
                    <div
                      key={idx}
                      className="p-2.5 rounded-xl bg-sky-500/10 border border-sky-500/25 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2 mb-1">
                        {isSafeHttpUrl(ev.source_url) ? (
                          <a
                            href={ev.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="font-bold text-sky-900 dark:text-sky-200 hover:underline flex items-center space-x-1"
                          >
                            <span>{ev.source_name}</span>
                            <ExternalLink className="w-2.5 h-2.5 shrink-0" />
                          </a>
                        ) : (
                          <span className="font-bold text-sky-900 dark:text-sky-200">
                            {ev.source_name}
                          </span>
                        )}
                        {ev.published_date && (
                          <span className="text-[10px] text-slate-600 dark:text-slate-400 flex items-center space-x-0.5 shrink-0">
                            <Calendar className="w-2.5 h-2.5" />
                            <span>{ev.published_date}</span>
                          </span>
                        )}
                      </div>
                      <blockquote className="italic text-slate-800 dark:text-slate-200 border-l-2 border-sky-500 pl-2 my-1 text-[11px]">
                        "{ev.snippet}"
                      </blockquote>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {totalEvidence === 0 && (
              <p className="text-xs text-slate-600 dark:text-slate-400 italic">
                No direct independent evidence was retrieved for this statement.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
