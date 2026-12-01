import React from 'react';
import { ExternalLink, RefreshCw, Globe, Calendar, User } from 'lucide-react';

interface ArticleHeaderProps {
  title: string;
  url: string;
  domain: string;
  author?: string | null;
  publishedDate?: string | null;
  onAnalyzeAgain: () => void;
  isLoading: boolean;
}

export const ArticleHeader: React.FC<ArticleHeaderProps> = ({
  title,
  url,
  domain,
  author,
  publishedDate,
  onAnalyzeAgain,
  isLoading,
}) => {
  return (
    <div className="glass-card glass-card-interactive rounded-2xl p-4 mb-3.5">
      {/* Top domain row */}
      <div className="flex items-center justify-between gap-2 mb-2.5 text-xs">
        <a
          href={url}
          target="_blank"
          rel="noopener noreferrer"
          className="tactile inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-full glass-subcard text-slate-700 dark:text-slate-200 font-medium hover:text-sky-700 dark:hover:text-sky-300"
        >
          <Globe className="w-3.5 h-3.5 text-sky-600 dark:text-sky-400 shrink-0" />
          <span className="truncate max-w-[165px]">{domain}</span>
          <ExternalLink className="w-3 h-3 opacity-70 shrink-0" />
        </a>

        <button
          onClick={onAnalyzeAgain}
          disabled={isLoading}
          className="tactile inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-xl bg-sky-500/15 hover:bg-sky-500/25 border border-sky-500/30 text-sky-800 dark:text-sky-200 font-semibold text-xs disabled:opacity-50 focus:outline-none focus:ring-2 focus:ring-sky-400/40"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
          <span>{isLoading ? 'Analyzing...' : 'Re-analyze'}</span>
        </button>
      </div>

      {/* Main Title */}
      <h1 className="text-[15px] font-bold text-slate-900 dark:text-white leading-snug mb-3">
        {title || 'Untracked Webpage'}
      </h1>

      {/* Author and Date Meta */}
      <div className="flex flex-wrap items-center gap-y-1 gap-x-3 text-xs text-slate-600 dark:text-slate-300 pt-2.5 border-t border-slate-200/60 dark:border-white/10">
        {author && (
          <div className="flex items-center space-x-1">
            <User className="w-3.5 h-3.5 text-slate-500 dark:text-slate-400" />
            <span className="truncate max-w-[150px] font-medium">{author}</span>
          </div>
        )}

        {publishedDate && (
          <div className="flex items-center space-x-1">
            <Calendar className="w-3.5 h-3.5 text-slate-500 dark:text-slate-400" />
            <span>{publishedDate.split('T')[0]}</span>
          </div>
        )}

        {!author && !publishedDate && (
          <span className="text-[11px] italic text-slate-500 dark:text-slate-400">
            Byline / Date not specified in article metadata
          </span>
        )}
      </div>
    </div>
  );
};
