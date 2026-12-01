import React, { useState } from 'react';
import { Newspaper, ChevronDown, Flame } from 'lucide-react';
import { HeadlineAnalysis } from '../types';

interface HeadlineAnalysisCardProps {
  headlineAnalysis: HeadlineAnalysis;
}

export const HeadlineAnalysisCard: React.FC<HeadlineAnalysisCardProps> = ({ headlineAnalysis }) => {
  const [expanded, setExpanded] = useState(false);

  const getStanceBadge = () => {
    switch (headlineAnalysis.headline_vs_content_stance) {
      case 'Consistent':
        return {
          label: 'Consistent with Body',
          bg: 'bg-emerald-500/15 text-emerald-800 dark:text-emerald-200 border-emerald-500/30',
        };
      case 'Exaggerated':
        return {
          label: 'Exaggerated vs. Body',
          bg: 'bg-amber-500/15 text-amber-800 dark:text-amber-200 border-amber-500/30',
        };
      case 'Contradicted':
        return {
          label: 'Contradicts Content',
          bg: 'bg-rose-500/15 text-rose-800 dark:text-rose-200 border-rose-500/30',
        };
      case 'Misleading':
      default:
        return {
          label: 'Misleading Framing',
          bg: 'bg-sky-500/15 text-sky-800 dark:text-sky-200 border-sky-500/30',
        };
    }
  };

  const stanceStyle = getStanceBadge();

  return (
    <div className="glass-card glass-card-interactive rounded-2xl p-4 mb-3.5">
      {/* Title Header */}
      <div className="flex items-center justify-between gap-2 mb-3">
        <div className="flex items-center space-x-2">
          <div className="p-1.5 rounded-xl bg-sky-500/15 border border-sky-500/25 text-sky-700 dark:text-sky-300">
            <Newspaper className="w-4 h-4" />
          </div>
          <span className="font-bold text-xs text-slate-900 dark:text-white">
            Headline Analysis
          </span>
        </div>

        <span className={`text-[10px] font-semibold px-2.5 py-0.5 rounded-full border ${stanceStyle.bg}`}>
          {stanceStyle.label}
        </span>
      </div>

      {/* Sensationalism Gauge Meter */}
      <div className="mb-3 glass-subcard rounded-xl p-3">
        <div className="flex items-center justify-between text-xs mb-1.5">
          <div className="flex items-center space-x-1.5 text-slate-700 dark:text-slate-300">
            <Flame className="w-3.5 h-3.5 text-orange-500" />
            <span className="font-semibold text-[11px]">Sensationalism Level</span>
          </div>
          <span className="font-bold text-[11px] text-slate-900 dark:text-white">
            {headlineAnalysis.sensationalism_score}% ({headlineAnalysis.emotional_tone})
          </span>
        </div>

        {/* Meter Bar */}
        <div className="h-1.5 w-full bg-slate-300/50 dark:bg-slate-700/60 rounded-full overflow-hidden">
          <div
            className={`h-full rounded-full transition-all duration-500 ${
              headlineAnalysis.sensationalism_score > 60
                ? 'bg-rose-500'
                : headlineAnalysis.sensationalism_score > 30
                ? 'bg-amber-400'
                : 'bg-emerald-500'
            }`}
            style={{ width: `${Math.max(headlineAnalysis.sensationalism_score, 5)}%` }}
          />
        </div>
      </div>

      {/* Rationale Narrative */}
      <p className="text-xs text-slate-700 dark:text-slate-200 leading-relaxed">
        {headlineAnalysis.explanation}
      </p>

      {/* Trigger Flags & Nuances */}
      {headlineAnalysis.flags.length > 0 && (
        <div className="mt-2.5 pt-2.5 border-t border-slate-200/60 dark:border-white/10">
          <button
            onClick={() => setExpanded(!expanded)}
            className="tactile flex items-center justify-between w-full text-[11px] text-slate-600 dark:text-slate-300 hover:text-sky-700 dark:hover:text-sky-300 font-semibold"
          >
            <span>Detected Triggers ({headlineAnalysis.flags.length})</span>
            <ChevronDown
              className={`w-3.5 h-3.5 transition-transform duration-200 ${expanded ? 'rotate-180' : ''}`}
            />
          </button>

          <div className="accordion-grid" data-open={expanded}>
            <div className="accordion-inner">
              <div className="flex flex-wrap gap-1.5 pt-2.5">
                {headlineAnalysis.flags.map((flag, idx) => (
                  <span
                    key={idx}
                    className="px-2.5 py-0.5 rounded-full bg-amber-500/15 border border-amber-500/30 text-amber-900 dark:text-amber-200 text-[10px] font-semibold"
                  >
                    {flag}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
