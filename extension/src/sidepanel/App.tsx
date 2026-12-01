import React, { useState, useEffect } from 'react';
import {
  Header,
} from '../components/Header';
import { WarningBanner } from '../components/WarningBanner';
import { ArticleHeader } from '../components/ArticleHeader';
import { OverallAssessmentCard } from '../components/OverallAssessmentCard';
import { SummaryCard } from '../components/SummaryCard';
import { ClaimsSection } from '../components/ClaimsSection';
import { SourceTransparencyCard } from '../components/SourceTransparencyCard';
import { DemoSelector } from '../components/DemoSelector';
import { SelectedTextAnalyzer } from '../components/SelectedTextAnalyzer';
import { HistoryModal } from '../components/HistoryModal';
import { SettingsModal } from '../components/SettingsModal';
import {
  TruthGuardReport,
  DemoItem,
  ExtractedPageContent,
} from '../types';
import {
  analyzeContent,
  analyzeSelectedClaim,
  checkHealth,
  fetchDemos,
  loadDemoScenario,
  getHistory,
  clearHistory,
} from '../services/api';
import { Shield, Sparkles, TextSelect, RefreshCw, AlertCircle } from 'lucide-react';

export type ThemeMode = 'light' | 'dark' | 'system';

export const App: React.FC = () => {
  const [theme, setTheme] = useState<ThemeMode>('system');
  const [systemPrefersDark, setSystemPrefersDark] = useState<boolean>(() => {
    return typeof window !== 'undefined'
      ? window.matchMedia('(prefers-color-scheme: dark)').matches
      : false;
  });

  const resolvedDarkMode = theme === 'system' ? systemPrefersDark : theme === 'dark';
  const [report, setReport] = useState<TruthGuardReport | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [isBackendHealthy, setIsBackendHealthy] = useState<boolean>(true);
  const [engineName, setEngineName] = useState<string>('CRED LEARN Engine');
  const [isDemoMode, setIsDemoMode] = useState<boolean>(true);

  // Modals & Panels
  const [demos, setDemos] = useState<DemoItem[]>([]);
  const [selectedDemoId, setSelectedDemoId] = useState<string | undefined>('health_misinfo');
  const [history, setHistory] = useState<TruthGuardReport[]>([]);
  const [isHistoryOpen, setIsHistoryOpen] = useState<boolean>(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState<boolean>(false);
  const [showTextAnalyzer, setShowTextAnalyzer] = useState<boolean>(false);
  const [selectedText, setSelectedText] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Listen to OS theme changes
  useEffect(() => {
    const media = window.matchMedia('(prefers-color-scheme: dark)');
    const listener = (e: MediaQueryListEvent) => {
      setSystemPrefersDark(e.matches);
    };
    media.addEventListener('change', listener);
    return () => media.removeEventListener('change', listener);
  }, []);

  // Initialize theme from storage
  useEffect(() => {
    chrome.storage.local.get(['truthguardTheme']).then((rawRes) => {
      const res = rawRes as Record<string, any>;
      if (res.truthguardTheme === 'dark' || res.truthguardTheme === 'light' || res.truthguardTheme === 'system') {
        setTheme(res.truthguardTheme);
      }
    });
  }, []);

  // Apply dark class and theme attributes to <html> and <body>
  useEffect(() => {
    const root = document.documentElement;
    const body = document.body;
    if (resolvedDarkMode) {
      root.classList.add('dark');
      body.classList.add('dark');
      root.setAttribute('data-theme', 'dark');
    } else {
      root.classList.remove('dark');
      body.classList.remove('dark');
      root.setAttribute('data-theme', 'light');
    }
  }, [resolvedDarkMode]);

  // Theme handlers
  const handleSetTheme = (newTheme: ThemeMode) => {
    setTheme(newTheme);
    chrome.storage.local.set({ truthguardTheme: newTheme });
  };

  const handleToggleTheme = () => {
    // Quick toggle between light and dark
    const next: ThemeMode = resolvedDarkMode ? 'light' : 'dark';
    handleSetTheme(next);
  };

  // Load initial data and inspect active page
  useEffect(() => {
    bootstrapApp();
  }, []);

  const bootstrapApp = async () => {
    setIsLoading(true);
    setErrorMsg(null);

    // 1. Check Backend Health
    const health = await checkHealth();
    setIsBackendHealthy(health.healthy);
    setEngineName(health.mode);

    // 2. Load Demos & History
    const demoList = await fetchDemos();
    setDemos(demoList);
    const hist = await getHistory();
    setHistory(hist);

    // 3. Check for pending selection from Context Menu
    try {
      const storage = (await chrome.storage.local.get(['pendingSelection'])) as Record<string, any>;
      if (storage.pendingSelection && storage.pendingSelection.text) {
        const sel = storage.pendingSelection;
        // Clear pendingSelection
        await chrome.storage.local.remove(['pendingSelection']);
        setSelectedText(sel.text);
        setShowTextAnalyzer(true);
        // Analyze selection directly
        await handleAnalyzeSelection(sel.text, sel.pageUrl, sel.pageTitle);
        setIsLoading(false);
        return;
      }
    } catch (e) {
      console.warn('Context menu selection check error:', e);
    }

    // 4. Try to extract current active tab content (skip search engine SERPs unless text is selected)
    let extracted = await extractActiveTab();
    const isSerp = (u: string) =>
      /(?:google\.[^/]+\/search|bing\.com\/search|duckduckgo\.com\/|search\.yahoo\.com)/i.test(u);
    if (
      extracted &&
      extracted.content &&
      extracted.content.length > 80 &&
      extracted.url.startsWith('http') &&
      (!isSerp(extracted.url) || !!extracted.selectedText)
    ) {
      try {
        await handleAnalyzeContent({
          url: extracted.url,
          title: extracted.title,
          content: extracted.content,
          author: extracted.author,
          published_date: extracted.published_date,
          selected_text: extracted.selectedText,
        });
        setIsLoading(false);
        return;
      } catch (err: any) {
        console.warn('Auto page analysis notice:', err);
      }
    }

    // 5. Default initial load: demonstration medical misinformation scenario
    try {
      const demoRes = await loadDemoScenario('health_misinfo');
      setReport(demoRes.report);
      setSelectedDemoId('health_misinfo');
      setIsDemoMode(true);
    } catch (err: any) {
      setErrorMsg('Could not connect to backend. Please ensure backend server is running on http://127.0.0.1:8000.');
    } finally {
      setIsLoading(false);
    }
  };

  const extractActiveTab = async (): Promise<ExtractedPageContent | null> => {
    try {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      if (!tab || !tab.id || !tab.url || tab.url.startsWith('chrome://') || tab.url.startsWith('chrome-extension://')) {
        return null;
      }

      // Tier 1: Try sending message to existing content script
      let extractedData: ExtractedPageContent | null = await new Promise((resolve) => {
        chrome.tabs.sendMessage(tab.id!, { type: 'EXTRACT_PAGE_CONTENT' }, (resp) => {
          if (chrome.runtime.lastError || !resp || !resp.data) {
            resolve(null);
          } else {
            resolve(resp.data);
          }
        });
      });

      // Tier 2: If content script was not yet injected (e.g. pre-existing tab), inject content.js on the fly!
      if (!extractedData && tab.id) {
        try {
          await chrome.scripting.executeScript({
            target: { tabId: tab.id },
            files: ['content.js'],
          });
          // Small pause to allow content script listeners to register
          await new Promise((r) => setTimeout(r, 150));
          extractedData = await new Promise((resolve) => {
            chrome.tabs.sendMessage(tab.id!, { type: 'EXTRACT_PAGE_CONTENT' }, (resp) => {
              if (chrome.runtime.lastError || !resp || !resp.data) {
                resolve(null);
              } else {
                resolve(resp.data);
              }
            });
          });
        } catch (injectionError) {
          console.warn('Scripting injection fallback notice:', injectionError);
        }
      }

      // Tier 3: Direct inline script execution fallback
      if (!extractedData && tab.id) {
        try {
          const results = await chrome.scripting.executeScript({
            target: { tabId: tab.id },
            func: () => {
              const url = window.location.href;
              const title = (
                document.querySelector('meta[property="og:title"]')?.getAttribute('content') ||
                document.querySelector('h1')?.textContent ||
                document.title ||
                'Webpage'
              ).trim();

              const selection = window.getSelection()?.toString().trim() || null;

              // Extract text
              let bodyText = '';
              const container = document.querySelector('article') || document.querySelector('main') || document.body;
              if (container) {
                const clone = container.cloneNode(true) as HTMLElement;
                clone.querySelectorAll('script, style, nav, footer, header, noscript, svg, form, iframe, button').forEach((el) => el.remove());
                bodyText = (clone.innerText || clone.textContent || '')
                  .split('\n')
                  .map((l) => l.trim())
                  .filter((l) => l.length > 20)
                  .join('\n\n')
                  .slice(0, 12000);
              }

              return {
                url,
                title,
                author: null,
                published_date: null,
                content: bodyText,
                selectedText: selection,
                isLikelyArticle: bodyText.length > 80,
              };
            },
          });

          if (results && results[0] && results[0].result) {
            extractedData = results[0].result as ExtractedPageContent;
          }
        } catch (inlineError) {
          console.warn('Inline scripting execution notice:', inlineError);
        }
      }

      return extractedData;
    } catch (e) {
      console.warn('extractActiveTab general error:', e);
      return null;
    }
  };

  const handleAnalyzeCurrentPage = async () => {
    setIsLoading(true);
    setErrorMsg(null);
    setSelectedDemoId(undefined);

    const extracted = await extractActiveTab();
    const isSerp = (u: string) =>
      /(?:google\.[^/]+\/search|bing\.com\/search|duckduckgo\.com\/|search\.yahoo\.com)/i.test(u);
    if (extracted && isSerp(extracted.url || '') && !extracted.selectedText) {
      setErrorMsg(
        'This looks like a search results page. Open an article or use "Verify Text" below to check a specific claim.'
      );
      setShowTextAnalyzer(true);
      setIsLoading(false);
      return;
    }
    if (!extracted || (!extracted.content && !extracted.title)) {
      setErrorMsg(
        'Could not extract text from the active tab. If you are on an internal browser page (like chrome:// or new tab), please open an article on the web (e.g., bbc.com, cnn.com) or use "Verify Text" below.'
      );
      setIsLoading(false);
      return;
    }

    try {
      await handleAnalyzeContent({
        url: extracted.url || 'https://webpage.analysis',
        title: extracted.title || 'Webpage Analysis',
        content: extracted.content || extracted.title || '',
        author: extracted.author,
        published_date: extracted.published_date,
        selected_text: extracted.selectedText,
      });
    } catch (err: any) {
      setErrorMsg(`Analysis failed: ${err.message || 'Please check if backend server is running.'}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleAnalyzeContent = async (payload: {
    url: string;
    title: string;
    content: string;
    author?: string | null;
    published_date?: string | null;
    selected_text?: string | null;
  }) => {
    const res = await analyzeContent(payload);
    setReport(res);
    setIsDemoMode(res.is_demo_mode);
    setEngineName(res.engine);
    // Refresh history
    const hist = await getHistory();
    setHistory(hist);
  };

  const handleAnalyzeSelection = async (text: string, contextUrl?: string, articleTitle?: string) => {
    setIsLoading(true);
    setReport(null);
    setErrorMsg(null);
    try {
      const res = await analyzeSelectedClaim(text, contextUrl, articleTitle);
      setReport(res);
      setIsDemoMode(res.is_demo_mode);
      setEngineName(res.engine);
      const hist = await getHistory();
      setHistory(hist);
    } catch (err: any) {
      setErrorMsg(`Claim analysis failed: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSelectDemo = async (demoId: string) => {
    setIsLoading(true);
    setErrorMsg(null);
    setSelectedDemoId(demoId);
    try {
      const demoRes = await loadDemoScenario(demoId);
      setReport(demoRes.report);
      setIsDemoMode(true);
      setEngineName(demoRes.report.engine);
      const hist = await getHistory();
      setHistory(hist);
    } catch (err: any) {
      setErrorMsg(`Demo scenario failed: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleClearHistory = async () => {
    await clearHistory();
    setHistory([]);
  };

  // Metrics for breakdown
  const claims = report?.claims || [];
  const supportedCount = claims.filter((c) => c.classification === 'Supported by evidence').length;
  const contradictedCount = claims.filter((c) => c.classification === 'Contradicted by evidence').length;
  const contextCount = claims.filter(
    (c) =>
      c.classification === 'Partially supported' ||
      c.classification === 'Misleading or missing context'
  ).length;
  const unverifiedCount = claims.filter(
    (c) => c.classification === 'Unverified / insufficient evidence'
  ).length;

  return (
    <div
      className={`min-h-screen ${
        resolvedDarkMode ? 'dark text-slate-100' : 'text-slate-900'
      } flex flex-col font-sans transition-colors duration-300`}
    >
      {/* Top Header */}
      <Header
        theme={theme}
        resolvedDarkMode={resolvedDarkMode}
        onToggleTheme={handleToggleTheme}
        isDemoMode={isDemoMode}
        engineName={engineName}
        isBackendHealthy={isBackendHealthy}
        onOpenHistory={() => setIsHistoryOpen(true)}
        onOpenSettings={() => setIsSettingsOpen(true)}
        historyCount={history.length}
      />

      {/* Main Body */}
      <main className="flex-1 p-3.5 max-w-xl mx-auto w-full pb-20">
        {/* Error notification */}
        {errorMsg && (
          <div className="p-3 rounded-2xl glass-card border-rose-300/60 dark:border-rose-500/30 bg-rose-500/10 text-rose-800 dark:text-rose-200 text-xs mb-3.5 flex items-start space-x-2 animate-fadeIn">
            <AlertCircle className="w-4 h-4 text-rose-600 dark:text-rose-400 shrink-0 mt-0.5" />
            <div className="flex-1">
              <span className="font-semibold block">Notice</span>
              <span>{errorMsg}</span>
            </div>
          </div>
        )}

        {/* Demo Mode Banner (Clearly Labeled as required!) */}
        {isDemoMode && (
          <div className="mb-3.5 px-3 py-2 rounded-2xl glass-card border-sky-300/50 dark:border-sky-500/25 text-[11px] text-slate-800 dark:text-slate-200 flex items-center justify-between gap-2 animate-fadeIn">
            <div className="flex items-center space-x-2 min-w-0">
              <Sparkles className="w-3.5 h-3.5 text-sky-600 dark:text-sky-400 shrink-0" />
              <span className="truncate">
                <strong className="font-semibold">Demonstration Mode:</strong> Verified fact datasets active.
              </span>
            </div>
            <span className="text-[10px] uppercase font-bold text-emerald-800 dark:text-emerald-300 bg-emerald-500/15 border border-emerald-500/30 px-2 py-0.5 rounded-full shrink-0">
              Verified Facts
            </span>
          </div>
        )}

        {/* Test Scenarios Switcher */}
        {demos.length > 0 && (
          <DemoSelector
            demos={demos}
            selectedDemoId={selectedDemoId}
            onSelectDemo={handleSelectDemo}
            isLoading={isLoading}
          />
        )}

        {/* Selected Text / Custom Claim Drawer */}
        {showTextAnalyzer && (
          <SelectedTextAnalyzer
            initialText={selectedText}
            onAnalyzeClaim={handleAnalyzeSelection}
            onInputChange={() => {
              setReport(null);
              setErrorMsg(null);
            }}
            isLoading={isLoading}
            onClose={() => setShowTextAnalyzer(false)}
          />
        )}

        {/* Main Content Area */}
        {isLoading ? (
          <div className="space-y-3.5 animate-fadeIn">
            {/* Status Glass Card */}
            <div className="glass-card rounded-2xl p-5 text-center space-y-2.5">
              <div className="w-10 h-10 rounded-2xl bg-gradient-to-tr from-sky-500/20 to-emerald-500/20 border border-sky-400/30 flex items-center justify-center mx-auto">
                <RefreshCw className="w-5 h-5 text-sky-600 dark:text-sky-400 animate-spin" />
              </div>
              <div className="font-bold text-sm text-slate-900 dark:text-white">
                Analyzing Claims &amp; Independent Evidence...
              </div>
              <p className="text-xs text-slate-600 dark:text-slate-300 max-w-xs mx-auto leading-relaxed">
                Extracting factual claims, querying knowledge bases, and evaluating source credibility.
              </p>
            </div>

            {/* Glass Shimmer Skeletons */}
            <div className="glass-card rounded-2xl p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div className="h-5 w-28 rounded-full glass-skeleton" />
                <div className="h-6 w-24 rounded-xl glass-skeleton" />
              </div>
              <div className="h-4 w-5/6 rounded-lg glass-skeleton" />
              <div className="h-4 w-2/3 rounded-lg glass-skeleton" />
            </div>

            <div className="glass-card rounded-2xl p-4 space-y-3">
              <div className="flex items-center space-x-3">
                <div className="w-9 h-9 rounded-xl glass-skeleton shrink-0" />
                <div className="flex-1 space-y-2">
                  <div className="h-4 w-36 rounded-full glass-skeleton" />
                  <div className="h-3 w-full rounded-lg glass-skeleton" />
                </div>
              </div>
              <div className="h-2 w-full rounded-full glass-skeleton" />
            </div>
          </div>
        ) : report ? (
          (() => {
            const nonVerifiableSet = new Set([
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
            const firstClaim = report.claims[0];
            const isNonVerifiableReport =
              report.claims.length === 1 &&
              !!firstClaim?.input_type &&
              nonVerifiableSet.has(firstClaim.input_type);

            if (isNonVerifiableReport) {
              const isIncomplete = firstClaim.input_type === 'INCOMPLETE';
              return (
                <div className="glass-card rounded-2xl p-5 border-amber-400/50 dark:border-amber-500/35 bg-amber-500/10 space-y-3 animate-fadeIn">
                  <div className="flex items-start space-x-3">
                    <div className="p-2 rounded-xl bg-amber-500/20 border border-amber-500/30 text-amber-800 dark:text-amber-300 shrink-0">
                      <AlertCircle className="w-5 h-5" />
                    </div>
                    <div className="flex-1 space-y-1.5">
                      <span className="inline-block text-[10px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-amber-500/20 text-amber-900 dark:text-amber-200 border border-amber-500/35">
                        {isIncomplete ? 'INCOMPLETE STATEMENT' : firstClaim.student_status || 'Needs Clarification'}
                      </span>
                      <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                        {isIncomplete
                          ? 'Your statement seems incomplete.'
                          : firstClaim.student_status || 'Please clarify your input.'}
                      </h3>
                      <p className="text-xs text-slate-700 dark:text-slate-200 leading-relaxed">
                        {isIncomplete
                          ? 'Please complete your statement before verifying it.'
                          : firstClaim.explanation}
                      </p>
                      <div className="p-2.5 rounded-xl glass-subcard text-xs italic text-slate-700 dark:text-slate-300">
                        "{firstClaim.claim_text}"
                      </div>
                    </div>
                  </div>
                  <div className="flex justify-end pt-1">
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedText(firstClaim.claim_text);
                        setShowTextAnalyzer(true);
                        setReport(null);
                      }}
                      className="tactile inline-flex items-center space-x-1.5 px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-sky-600 to-emerald-600 text-white font-semibold text-xs shadow-sm"
                    >
                      <TextSelect className="w-3.5 h-3.5" />
                      <span>Edit Statement</span>
                    </button>
                  </div>
                </div>
              );
            }

            return (
              <div className="animate-fadeIn">
                {/* Warning Banner (Friendly, non-blocking) */}
                <WarningBanner
                  hasWarning={report.has_warning}
                  warningReason={report.warning_reason}
                  affectedClaims={report.warning_affected_claims}
                />

                {/* Article Header & Re-analyze trigger */}
                <ArticleHeader
                  title={report.article_title}
                  url={report.source_url}
                  domain={report.domain}
                  author={report.author}
                  publishedDate={report.published_date}
                  onAnalyzeAgain={handleAnalyzeCurrentPage}
                  isLoading={isLoading}
                />

                {/* Overall Assessment (Categorical, NO single truth score) */}
                <OverallAssessmentCard
                  assessment={report.overall_evidence_assessment}
                  summary={report.assessment_summary}
                  claimsCount={claims.length}
                  supportedCount={supportedCount}
                  contradictedCount={contradictedCount}
                  contextCount={contextCount}
                  unverifiedCount={unverifiedCount}
                />

                {/* AI Article Summary */}
                <SummaryCard summary={report.summary} />

                {/* Claim-by-Claim Breakdown & Evidence Comparison */}
                <ClaimsSection claims={report.claims} />

                {/* Source Transparency Assessment */}
                <SourceTransparencyCard transparency={report.source_transparency} />
              </div>
            );
          })()
        ) : null}
      </main>

      {/* Floating Bottom Quick Action Bar */}
      <footer className="fixed bottom-0 left-0 right-0 z-20 glass-bar border-t p-2.5 px-3.5 flex items-center justify-between gap-2">
        <button
          onClick={handleAnalyzeCurrentPage}
          disabled={isLoading}
          className="tactile flex-1 inline-flex items-center justify-center space-x-1.5 py-2.5 px-3.5 rounded-xl bg-gradient-to-r from-sky-600 to-emerald-600 hover:from-sky-500 hover:to-emerald-500 text-white font-semibold text-xs shadow-md shadow-sky-600/20 disabled:opacity-50 focus:outline-none focus:ring-2 focus:ring-sky-400/50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
          <span>Analyze Active Page</span>
        </button>

        <button
          onClick={() => setShowTextAnalyzer(!showTextAnalyzer)}
          className={`tactile inline-flex items-center space-x-1.5 py-2.5 px-3.5 rounded-xl glass-subcard font-semibold text-xs focus:outline-none focus:ring-2 focus:ring-sky-400/40 ${
            showTextAnalyzer
              ? 'border-sky-500/60 text-sky-700 dark:text-sky-300'
              : 'text-slate-700 dark:text-slate-200'
          }`}
          title="Verify Selected Passage"
        >
          <TextSelect className="w-3.5 h-3.5" />
          <span>Verify Text</span>
        </button>
      </footer>

      {/* Modals */}
      <HistoryModal
        isOpen={isHistoryOpen}
        onClose={() => setIsHistoryOpen(false)}
        history={history}
        onSelectReport={(rep) => {
          setReport(rep);
          setIsDemoMode(rep.is_demo_mode);
          setEngineName(rep.engine);
        }}
        onClearHistory={handleClearHistory}
      />

      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        onRefreshHealth={() => checkHealth().then((h) => setIsBackendHealthy(h.healthy))}
        theme={theme}
        onSelectTheme={handleSetTheme}
      />
    </div>
  );
};
