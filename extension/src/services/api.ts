/**
 * CRED LEARN AI - API Client and Storage Service
 */

import { TruthGuardReport, DemoItem, ExtractedPageContent, EvidenceItem, DebertaVerdict, QuizQuestion } from '../types';

const DEFAULT_BACKEND_URL = 'http://127.0.0.1:8000/api';

export async function getBackendUrl(): Promise<string> {
  try {
    const res = await chrome.storage.local.get(['customBackendUrl']);
    const saved = ((res as Record<string, any>).customBackendUrl || '').trim();
    // Migrate stale port 8001 setting to upgraded port 8000 unified backend
    if (!saved || saved.includes(':8001')) {
      return DEFAULT_BACKEND_URL;
    }
    return saved;
  } catch {
    return DEFAULT_BACKEND_URL;
  }
}

async function fetchWithTimeout(
  url: string,
  options: RequestInit = {},
  timeoutMs: number = 45000
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } catch (err: any) {
    if (err?.name === 'AbortError') {
      throw new Error('Request timed out. Please try again.');
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export async function checkHealth(): Promise<{ healthy: boolean; geminiActive: boolean; mode: string }> {
  try {
    const baseUrl = await getBackendUrl();
    const resp = await fetchWithTimeout(`${baseUrl}/health`, { method: 'GET' }, 8000);
    if (!resp.ok) return { healthy: false, geminiActive: false, mode: 'Offline' };
    const data = await resp.json();
    return {
      healthy: true,
      geminiActive: !!data.gemini_active,
      mode: data.default_mode || 'Local Engine',
    };
  } catch {
    return { healthy: false, geminiActive: false, mode: 'Offline' };
  }
}

export async function analyzeContent(
  payload: {
    url: string;
    title: string;
    content: string;
    author?: string | null;
    published_date?: string | null;
    selected_text?: string | null;
  }
): Promise<TruthGuardReport> {
  const baseUrl = await getBackendUrl();
  const resp = await fetchWithTimeout(
    `${baseUrl}/analyze`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    },
    45000
  );

  if (!resp.ok) {
    const errorText = await resp.text();
    throw new Error(`Analysis failed (${resp.status}): ${errorText}`);
  }

  const report: TruthGuardReport = await resp.json();
  await saveReportToHistory(report);
  return report;
}

export async function analyzeSelectedClaim(
  claimText: string,
  contextUrl?: string,
  articleTitle?: string
): Promise<TruthGuardReport> {
  const baseUrl = await getBackendUrl();
  const resp = await fetchWithTimeout(
    `${baseUrl}/analyze-claim`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        claim_text: claimText,
        context_url: contextUrl,
        article_title: articleTitle,
      }),
    },
    45000
  );

  if (!resp.ok) {
    throw new Error(`Claim analysis failed (${resp.status})`);
  }

  const report: TruthGuardReport = await resp.json();
  await saveReportToHistory(report);
  return report;
}

export async function fetchDemos(): Promise<DemoItem[]> {
  try {
    const baseUrl = await getBackendUrl();
    const resp = await fetch(`${baseUrl}/demos`);
    if (!resp.ok) return [];
    const data = await resp.json();
    return data.demos || [];
  } catch {
    return [];
  }
}

export async function loadDemoScenario(demoId: string): Promise<{ article: any; report: TruthGuardReport }> {
  const baseUrl = await getBackendUrl();
  const resp = await fetch(`${baseUrl}/demos/${demoId}`);
  if (!resp.ok) {
    throw new Error(`Could not load demo scenario ${demoId}`);
  }
  const data = await resp.json();
  await saveReportToHistory(data.report);
  return data;
}

// Chrome Storage History helpers
export async function saveReportToHistory(report: TruthGuardReport): Promise<void> {
  try {
    const res = await chrome.storage.local.get(['truthguardHistory']);
    const history: TruthGuardReport[] = (res as Record<string, any>).truthguardHistory || [];

    // Filter out duplicates with same URL or Title
    const filtered = history.filter((h) => h.source_url !== report.source_url && h.article_title !== report.article_title);

    filtered.unshift(report);
    // Keep max 20 reports
    const capped = filtered.slice(0, 20);
    await chrome.storage.local.set({ truthguardHistory: capped });
  } catch (e) {
    console.warn('Failed to save history in local storage:', e);
  }
}

export async function getHistory(): Promise<TruthGuardReport[]> {
  try {
    const res = await chrome.storage.local.get(['truthguardHistory']);
    return (res as Record<string, any>).truthguardHistory || [];
  } catch {
    return [];
  }
}

export async function clearHistory(): Promise<void> {
  try {
    await chrome.storage.local.remove(['truthguardHistory']);
  } catch (e) {
    console.warn('Failed to clear history:', e);
  }
}

// ============================================================================
// Gemini AI Learning Layer Endpoints
// ============================================================================

const GEMINI_FALLBACK_BASE = 'http://127.0.0.1:8000/api';

async function postGeminiEndpoint<T>(
  path: string,
  payload: Record<string, any>
): Promise<T & { ok: boolean; error?: string }> {
  const baseUrl = await getBackendUrl();
  const urls = baseUrl.replace(/\/$/, '') === GEMINI_FALLBACK_BASE
    ? [`${baseUrl}${path}`]
    : [`${baseUrl}${path}`, `${GEMINI_FALLBACK_BASE}${path}`];

  for (const url of urls) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 25000);
    try {
      const resp = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
        signal: controller.signal,
      });
      clearTimeout(timer);
      if (resp.status === 404) {
        continue; // Try fallback Gemini backend on port 8000
      }
      const data = await resp.json();
      if (!resp.ok && !data.error) {
        const detailMsg = Array.isArray(data.detail)
          ? data.detail.map((d: any) => d?.msg).filter(Boolean).join('; ')
          : data.detail;
        return { ok: false, error: detailMsg || `Request failed (${resp.status})` } as any;
      }
      return data;
    } catch {
      clearTimeout(timer);
      continue;
    }
  }
  return {
    ok: false,
    error: 'Gemini is temporarily unavailable. Your fact-check result is still available.',
  } as any;
}

export async function explainWithGemini(payload: {
  claim: string;
  verdict: DebertaVerdict;
  confidence: string;
  evidence: EvidenceItem[];
}): Promise<{ ok: boolean; explanation?: string; error?: string }> {
  return postGeminiEndpoint('/gemini/explain', payload);
}

export async function askCredLearn(payload: {
  claim: string;
  verdict: DebertaVerdict;
  confidence: string;
  evidence: EvidenceItem[];
  question: string;
  history?: Array<{ role: 'user' | 'assistant'; text: string }>;
}): Promise<{ ok: boolean; answer?: string; error?: string }> {
  return postGeminiEndpoint('/gemini/ask', payload);
}

export async function simplifyTopicWithGemini(payload: {
  claim: string;
  verdict: DebertaVerdict;
  confidence: string;
  evidence: EvidenceItem[];
}): Promise<{ ok: boolean; simplified_explanation?: string; error?: string }> {
  return postGeminiEndpoint('/gemini/simplify', payload);
}

export async function generateQuizWithGemini(payload: {
  claim: string;
  verdict: DebertaVerdict;
  confidence: string;
  evidence: EvidenceItem[];
}): Promise<{ ok: boolean; questions?: QuizQuestion[]; error?: string }> {
  return postGeminiEndpoint('/gemini/quiz', payload);
}
