import React, { useState } from 'react';
import { ShieldAlert, CheckCircle2, XCircle, ChevronDown, FileCheck } from 'lucide-react';
import { SourceTransparency } from '../types';

interface SourceTransparencyCardProps {
  transparency: SourceTransparency;
}

export const SourceTransparencyCard: React.FC<SourceTransparencyCardProps> = ({ transparency }) => {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="glass-card glass-card-interactive rounded-2xl p-4 mb-4">
      {/* Header */}
      <div className="flex items-center justify-between gap-2 mb-3">
        <div className="flex items-center space-x-2 min-w-0">
          <div className="p-1.5 rounded-xl bg-teal-500/15 border border-teal-500/25 text-teal-700 dark:text-teal-300 shrink-0">
            <ShieldAlert className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <h3 className="font-bold text-xs text-slate-900 dark:text-white">
              Source Transparency Audit
            </h3>
            <span className="text-[10px] text-slate-500 dark:text-slate-400 block truncate">
              Domain alone does not prove truth or falsity
            </span>
          </div>
        </div>

        <span className="text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-teal-500/15 text-teal-800 dark:text-teal-200 border border-teal-500/30 shrink-0">
          {transparency.domain_trust_indicator}
        </span>
      </div>

      {/* Grid of 4 Transparency Indicators */}
      <div className="grid grid-cols-2 gap-2 mb-3 text-xs">
        {/* Publisher Type */}
        <div className="p-2.5 rounded-xl glass-subcard">
          <span className="text-[10px] text-slate-500 dark:text-slate-400 block mb-0.5">
            Publisher Category
          </span>
          <span className="font-bold text-slate-900 dark:text-white truncate block">
            {transparency.publisher_type}
          </span>
        </div>

        {/* Author Transparency */}
        <div className="p-2.5 rounded-xl glass-subcard">
          <span className="text-[10px] text-slate-500 dark:text-slate-400 block mb-0.5">
            Author Byline
          </span>
          <div className="flex items-center space-x-1">
            {transparency.has_author_byline ? (
              <>
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                <span className="font-bold text-slate-900 dark:text-white truncate">
                  {transparency.author_name || 'Named Byline'}
                </span>
              </>
            ) : (
              <>
                <XCircle className="w-3.5 h-3.5 text-amber-500 shrink-0" />
                <span className="font-semibold text-slate-700 dark:text-slate-300">
                  Anonymous / Staff
                </span>
              </>
            )}
          </div>
        </div>

        {/* References / Citations */}
        <div className="p-2.5 rounded-xl glass-subcard">
          <span className="text-[10px] text-slate-500 dark:text-slate-400 block mb-0.5">
            In-Text References
          </span>
          <div className="flex items-center space-x-1">
            <FileCheck className="w-3.5 h-3.5 text-sky-500 shrink-0" />
            <span className="font-bold text-slate-900 dark:text-white">
              {transparency.citations_count} citations
            </span>
          </div>
        </div>

        {/* Publication Timestamp */}
        <div className="p-2.5 rounded-xl glass-subcard">
          <span className="text-[10px] text-slate-500 dark:text-slate-400 block mb-0.5">
            Date Stamp
          </span>
          <div className="flex items-center space-x-1">
            {transparency.has_publication_date ? (
              <>
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                <span className="font-bold text-slate-900 dark:text-white truncate">
                  {transparency.publication_date
                    ? transparency.publication_date.split('T')[0]
                    : 'Present'}
                </span>
              </>
            ) : (
              <>
                <XCircle className="w-3.5 h-3.5 text-amber-500 shrink-0" />
                <span className="font-semibold text-slate-700 dark:text-slate-300">Undated</span>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Corroboration status */}
      <div className="p-2.5 rounded-xl bg-sky-500/10 border border-sky-500/25 text-xs text-slate-800 dark:text-slate-200 mb-2.5">
        <span className="font-bold block mb-0.5 text-[11px] text-sky-900 dark:text-sky-200">
          Independent Corroboration:
        </span>
        <span className="text-[11px] leading-relaxed">{transparency.corroboration_status}</span>
      </div>

      {/* Expandable Transparency Checklist Notes */}
      {transparency.transparency_notes.length > 0 && (
        <div className="pt-2.5 border-t border-slate-200/60 dark:border-white/10">
          <button
            onClick={() => setExpanded(!expanded)}
            className="tactile flex items-center justify-between w-full text-[11px] text-slate-600 dark:text-slate-300 hover:text-sky-700 dark:hover:text-sky-300 font-semibold"
          >
            <span>Detailed Transparency Notes ({transparency.transparency_notes.length})</span>
            <ChevronDown
              className={`w-3.5 h-3.5 transition-transform duration-200 ${expanded ? 'rotate-180' : ''}`}
            />
          </button>

          <div className="accordion-grid" data-open={expanded}>
            <div className="accordion-inner">
              <ul className="pt-2 space-y-1.5 text-[11px] text-slate-700 dark:text-slate-300">
                {transparency.transparency_notes.map((note, idx) => (
                  <li key={idx} className="flex items-start space-x-1.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-teal-500 shrink-0 mt-1.5" />
                    <span>{note}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
