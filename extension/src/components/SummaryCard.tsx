import React, { useState } from 'react';
import { BookOpen, CheckCircle2, AlertCircle, HelpCircle } from 'lucide-react';
import { ArticleSummary } from '../types';

interface SummaryCardProps {
  summary: ArticleSummary;
}

const TABS: Array<{ id: 'overview' | 'verified' | 'uncertain' | 'context'; label: string }> = [
  { id: 'overview', label: 'Overview' },
  { id: 'verified', label: 'Verified' },
  { id: 'uncertain', label: 'Uncertain' },
  { id: 'context', label: 'Context' },
];

export const SummaryCard: React.FC<SummaryCardProps> = ({ summary }) => {
  const [activeTab, setActiveTab] = useState<'overview' | 'verified' | 'uncertain' | 'context'>('overview');
  const activeIndex = TABS.findIndex((t) => t.id === activeTab);

  return (
    <div className="glass-card glass-card-interactive rounded-2xl p-4 mb-3.5">
      {/* Header */}
      <div className="flex items-center space-x-2 mb-3">
        <div className="p-1.5 rounded-xl bg-sky-500/15 border border-sky-500/25 text-sky-700 dark:text-sky-300">
          <BookOpen className="w-4 h-4" />
        </div>
        <span className="font-bold text-xs text-slate-900 dark:text-white">
          AI Article Summary &amp; Context
        </span>
      </div>

      {/* Sliding Pill Tabs */}
      <div className="relative grid grid-cols-4 p-1 glass-subcard rounded-xl mb-3 text-[11px] font-medium">
        {/* Sliding Indicator */}
        <div
          className="absolute top-1 bottom-1 left-1 w-[calc((100%-8px)/4)] rounded-lg bg-white/90 dark:bg-slate-700/90 shadow-xs border border-white/80 dark:border-white/10 transition-transform duration-250 ease-out pointer-events-none"
          style={{ transform: `translateX(${activeIndex * 100}%)` }}
        />

        {TABS.map((tab) => {
          const isActive = activeTab === tab.id;
          const activeColor =
            tab.id === 'verified'
              ? 'text-emerald-700 dark:text-emerald-300'
              : tab.id === 'uncertain'
              ? 'text-rose-700 dark:text-rose-300'
              : tab.id === 'context'
              ? 'text-amber-700 dark:text-amber-300'
              : 'text-slate-900 dark:text-white';

          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`relative z-10 py-1.5 rounded-lg transition-colors duration-200 active:scale-[0.98] ${
                isActive
                  ? `${activeColor} font-bold`
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
              }`}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab Panels */}
      {activeTab === 'overview' && (
        <div className="space-y-2 text-xs text-slate-700 dark:text-slate-200 leading-relaxed animate-fadeIn">
          <p className="glass-subcard p-3 rounded-xl">{summary.tldr}</p>
        </div>
      )}

      {activeTab === 'verified' && (
        <div className="space-y-2 text-xs animate-fadeIn">
          {summary.verified_elements.map((elem, idx) => (
            <div key={idx} className="flex items-start space-x-2 text-slate-800 dark:text-slate-200">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400 shrink-0 mt-0.5" />
              <span className="leading-relaxed">{elem}</span>
            </div>
          ))}
        </div>
      )}

      {activeTab === 'uncertain' && (
        <div className="space-y-2 text-xs animate-fadeIn">
          {summary.uncertain_or_disputed.map((elem, idx) => (
            <div key={idx} className="flex items-start space-x-2 text-slate-800 dark:text-slate-200">
              <HelpCircle className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
              <span className="leading-relaxed">{elem}</span>
            </div>
          ))}
        </div>
      )}

      {activeTab === 'context' && (
        <div className="space-y-2 text-xs animate-fadeIn">
          {summary.important_missing_context.map((ctx, idx) => (
            <div
              key={idx}
              className="flex items-start space-x-2 p-2.5 rounded-xl bg-amber-500/12 border border-amber-500/30 text-amber-950 dark:text-amber-200"
            >
              <AlertCircle className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
              <span className="leading-relaxed">{ctx}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
