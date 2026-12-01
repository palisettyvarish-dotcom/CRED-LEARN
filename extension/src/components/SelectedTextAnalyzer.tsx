import React, { useState, useEffect } from 'react';
import { Search, TextSelect, X } from 'lucide-react';

interface SelectedTextAnalyzerProps {
  initialText?: string | null;
  onAnalyzeClaim: (text: string) => void;
  onInputChange?: (text: string) => void;
  isLoading: boolean;
  onClose?: () => void;
}

export const SelectedTextAnalyzer: React.FC<SelectedTextAnalyzerProps> = ({
  initialText = '',
  onAnalyzeClaim,
  onInputChange,
  isLoading,
  onClose,
}) => {
  const [claimText, setClaimText] = useState(initialText || '');

  useEffect(() => {
    if (initialText !== undefined && initialText !== null) {
      setClaimText(initialText);
    }
  }, [initialText]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (claimText.trim().length >= 2) {
      onAnalyzeClaim(claimText.trim());
    }
  };

  return (
    <div className="glass-card rounded-2xl p-4 mb-3.5 animate-fadeIn">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center space-x-2">
          <div className="p-1.5 rounded-xl bg-sky-500/15 border border-sky-500/25 text-sky-700 dark:text-sky-300">
            <TextSelect className="w-4 h-4" />
          </div>
          <h3 className="font-bold text-xs text-slate-900 dark:text-white">
            Analyze Selected Passage or Claim
          </h3>
        </div>
        {onClose && (
          <button
            onClick={onClose}
            className="tactile p-1.5 rounded-lg glass-subcard text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-white"
            aria-label="Close"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        )}
      </div>

      <p className="text-[11px] text-slate-600 dark:text-slate-300 mb-2.5 leading-relaxed">
        Highlight text on any article, or paste a specific statement below to search for supporting and contradicting evidence.
      </p>

      <form onSubmit={handleSubmit} className="space-y-2.5">
        <textarea
          value={claimText}
          onChange={(e) => {
            setClaimText(e.target.value);
            onInputChange?.(e.target.value);
          }}
          placeholder="e.g. NASA's James Webb Space Telescope detected water vapor in an exoplanet atmosphere..."
          rows={3}
          className="w-full text-xs p-3 rounded-xl glass-subcard text-slate-900 dark:text-white placeholder-slate-500 dark:placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-sky-400/50 focus:border-sky-400/60 transition"
        />

        <div className="flex items-center justify-between">
          <span className="text-[10px] font-medium text-slate-500 dark:text-slate-400">
            {claimText.length > 0 ? `${claimText.length} characters` : 'Enter a complete factual statement'}
          </span>

          <button
            type="submit"
            disabled={isLoading || claimText.trim().length < 2}
            className="tactile inline-flex items-center space-x-1.5 px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-sky-600 to-emerald-600 hover:from-sky-500 hover:to-emerald-500 text-white font-semibold text-xs shadow-sm disabled:opacity-50 focus:outline-none focus:ring-2 focus:ring-sky-400/50"
          >
            <Search className="w-3.5 h-3.5" />
            <span>{isLoading ? 'Verifying...' : 'Verify Claim'}</span>
          </button>
        </div>
      </form>
    </div>
  );
};
