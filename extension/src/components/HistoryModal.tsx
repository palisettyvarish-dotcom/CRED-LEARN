import React from 'react';
import { History, X, Trash2 } from 'lucide-react';
import { TruthGuardReport } from '../types';

interface HistoryModalProps {
  isOpen: boolean;
  onClose: () => void;
  history: TruthGuardReport[];
  onSelectReport: (report: TruthGuardReport) => void;
  onClearHistory: () => void;
}

export const HistoryModal: React.FC<HistoryModalProps> = ({
  isOpen,
  onClose,
  history,
  onSelectReport,
  onClearHistory,
}) => {
  if (!isOpen) return null;

  const getAssessmentBadge = (assessment: string) => {
    switch (assessment) {
      case 'Strong Evidence Support':
        return (
          <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 text-emerald-800 dark:text-emerald-200 border border-emerald-500/30">
            Supported
          </span>
        );
      case 'Significant Misinformation Detected':
        return (
          <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-500/15 text-rose-800 dark:text-rose-200 border border-rose-500/30">
            Misinformation
          </span>
        );
      case 'Partially Supported with Context Needed':
        return (
          <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-500/15 text-amber-900 dark:text-amber-200 border border-amber-500/30">
            Needs Context
          </span>
        );
      default:
        return (
          <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-slate-500/15 text-slate-800 dark:text-slate-200 border border-slate-400/30">
            Unverified
          </span>
        );
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/45 backdrop-blur-sm flex items-center justify-center p-3 animate-fadeIn">
      <div className="glass-modal rounded-2xl w-full max-w-sm max-h-[85vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-slate-200/60 dark:border-white/10">
          <div className="flex items-center space-x-2">
            <History className="w-4 h-4 text-sky-600 dark:text-sky-400" />
            <h3 className="font-bold text-sm text-slate-900 dark:text-white">Analysis History</h3>
          </div>
          <button
            onClick={onClose}
            className="tactile p-1.5 rounded-lg glass-subcard text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
            aria-label="Close"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* List */}
        <div className="flex-1 overflow-y-auto p-4 space-y-2.5">
          {history.length === 0 ? (
            <div className="text-center py-8 text-xs text-slate-600 dark:text-slate-400">
              No recent analyses saved yet.
            </div>
          ) : (
            history.map((item, idx) => (
              <div
                key={idx}
                onClick={() => {
                  onSelectReport(item);
                  onClose();
                }}
                className="tactile p-3 rounded-xl glass-subcard hover:border-sky-400/50 cursor-pointer group"
              >
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-[10px] font-medium text-slate-500 dark:text-slate-400 truncate max-w-[150px]">
                    {item.domain}
                  </span>
                  {getAssessmentBadge(item.overall_evidence_assessment)}
                </div>
                <h4 className="text-xs font-bold text-slate-900 dark:text-white line-clamp-2 mb-1 group-hover:text-sky-700 dark:group-hover:text-sky-300 transition-colors">
                  {item.article_title}
                </h4>
                <div className="flex items-center justify-between text-[10px] text-slate-500 dark:text-slate-400 pt-1.5 border-t border-slate-200/50 dark:border-white/10">
                  <span>{item.claims.length} claims verified</span>
                  <span>{new Date(item.analyzed_at).toLocaleDateString()}</span>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Footer */}
        {history.length > 0 && (
          <div className="p-3 border-t border-slate-200/60 dark:border-white/10 flex justify-between items-center">
            <button
              onClick={onClearHistory}
              className="tactile inline-flex items-center space-x-1 text-xs font-semibold text-rose-600 dark:text-rose-400 hover:underline"
            >
              <Trash2 className="w-3.5 h-3.5" />
              <span>Clear History</span>
            </button>
            <span className="text-[10px] text-slate-500 dark:text-slate-400">
              {history.length} items saved locally
            </span>
          </div>
        )}
      </div>
    </div>
  );
};
