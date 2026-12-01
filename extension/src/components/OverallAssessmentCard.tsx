import React from 'react';
import { CheckCircle2, AlertOctagon, HelpCircle, AlertTriangle } from 'lucide-react';

interface OverallAssessmentCardProps {
  assessment:
    | 'Strong Evidence Support'
    | 'Partially Supported with Context Needed'
    | 'Significant Misinformation Detected'
    | 'Unverified / Insufficient Evidence';
  summary: string;
  claimsCount: number;
  supportedCount: number;
  contradictedCount: number;
  contextCount: number;
  unverifiedCount: number;
}

export const OverallAssessmentCard: React.FC<OverallAssessmentCardProps> = ({
  assessment,
  summary,
  claimsCount,
  supportedCount,
  contradictedCount,
  contextCount,
  unverifiedCount,
}) => {
  const getBadgeStyle = () => {
    switch (assessment) {
      case 'Strong Evidence Support':
        return {
          tint: 'border-emerald-400/45 dark:border-emerald-500/35 bg-emerald-500/10',
          badgeBg: 'bg-emerald-600 text-white shadow-xs',
          icon: <CheckCircle2 className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />,
          title: 'Strong Evidence Support',
        };
      case 'Significant Misinformation Detected':
        return {
          tint: 'border-rose-400/45 dark:border-rose-500/35 bg-rose-500/10',
          badgeBg: 'bg-rose-600 text-white shadow-xs',
          icon: <AlertOctagon className="w-5 h-5 text-rose-600 dark:text-rose-400" />,
          title: 'Misinformation Detected',
        };
      case 'Partially Supported with Context Needed':
        return {
          tint: 'border-amber-400/45 dark:border-amber-500/35 bg-amber-500/10',
          badgeBg: 'bg-amber-600 text-white shadow-xs',
          icon: <AlertTriangle className="w-5 h-5 text-amber-600 dark:text-amber-400" />,
          title: 'Needs Context / Mixed Evidence',
        };
      case 'Unverified / Insufficient Evidence':
      default:
        return {
          tint: 'border-slate-400/40 dark:border-slate-500/30 bg-slate-500/10',
          badgeBg: 'bg-slate-700 text-white shadow-xs',
          icon: <HelpCircle className="w-5 h-5 text-slate-600 dark:text-slate-300" />,
          title: 'Unverified / Insufficient Evidence',
        };
    }
  };

  const style = getBadgeStyle();
  const safeCount = claimsCount || 1;

  return (
    <div className={`glass-card glass-card-interactive rounded-2xl p-4 border ${style.tint} mb-3.5`}>
      {/* Assessment Header */}
      <div className="flex items-start space-x-3 mb-2.5">
        <div className="p-2 rounded-xl glass-subcard shrink-0">{style.icon}</div>
        <div className="flex-1 min-w-0">
          <span
            className={`inline-block text-[10px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full ${style.badgeBg}`}
          >
            {style.title}
          </span>
          <p className="mt-1.5 text-xs text-slate-800 dark:text-slate-200 leading-relaxed font-medium">
            {summary}
          </p>
        </div>
      </div>

      {/* Claim Breakdown Distribution Bar */}
      <div className="mt-3 pt-3 border-t border-slate-200/60 dark:border-white/10">
        <div className="flex items-center justify-between text-[11px] text-slate-600 dark:text-slate-300 mb-1.5 font-medium">
          <span>Claims Breakdown ({claimsCount} total)</span>
          <span className="italic text-[10px] text-slate-500 dark:text-slate-400">
            No single numerical score
          </span>
        </div>

        {/* Visual Multi-Segment Pill Bar */}
        <div className="h-2 w-full rounded-full bg-slate-300/50 dark:bg-slate-800/70 overflow-hidden flex">
          {supportedCount > 0 && (
            <div
              style={{ width: `${(supportedCount / safeCount) * 100}%` }}
              className="bg-emerald-500 h-full transition-all duration-500"
              title={`${supportedCount} Supported`}
            />
          )}
          {contextCount > 0 && (
            <div
              style={{ width: `${(contextCount / safeCount) * 100}%` }}
              className="bg-amber-400 h-full transition-all duration-500"
              title={`${contextCount} Needs Context`}
            />
          )}
          {contradictedCount > 0 && (
            <div
              style={{ width: `${(contradictedCount / safeCount) * 100}%` }}
              className="bg-rose-500 h-full transition-all duration-500"
              title={`${contradictedCount} Contradicted`}
            />
          )}
          {unverifiedCount > 0 && (
            <div
              style={{ width: `${(unverifiedCount / safeCount) * 100}%` }}
              className="bg-slate-400 dark:bg-slate-500 h-full transition-all duration-500"
              title={`${unverifiedCount} Unverified`}
            />
          )}
        </div>

        {/* Legend */}
        <div className="grid grid-cols-4 gap-1 mt-2 text-[10px] font-medium text-slate-700 dark:text-slate-300">
          <div className="flex items-center space-x-1">
            <span className="w-2 h-2 rounded-full bg-emerald-500 shrink-0" />
            <span className="truncate">{supportedCount} Supported</span>
          </div>
          <div className="flex items-center space-x-1">
            <span className="w-2 h-2 rounded-full bg-rose-500 shrink-0" />
            <span className="truncate">{contradictedCount} Contradicted</span>
          </div>
          <div className="flex items-center space-x-1">
            <span className="w-2 h-2 rounded-full bg-amber-400 shrink-0" />
            <span className="truncate">{contextCount} Context</span>
          </div>
          <div className="flex items-center space-x-1">
            <span className="w-2 h-2 rounded-full bg-slate-400 dark:bg-slate-500 shrink-0" />
            <span className="truncate">{unverifiedCount} Unverified</span>
          </div>
        </div>
      </div>
    </div>
  );
};
