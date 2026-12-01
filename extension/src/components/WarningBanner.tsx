import React from 'react';
import { AlertTriangle, Info } from 'lucide-react';

interface WarningBannerProps {
  hasWarning: boolean;
  warningReason?: string | null;
  affectedClaims: string[];
}

export const WarningBanner: React.FC<WarningBannerProps> = ({
  hasWarning,
  warningReason,
  affectedClaims,
}) => {
  if (!hasWarning) return null;

  return (
    <div className="glass-card rounded-2xl border-amber-400/50 dark:border-amber-500/35 bg-amber-500/10 p-3.5 mb-3.5 animate-fadeIn">
      <div className="flex items-start space-x-3">
        <div className="p-1.5 rounded-xl bg-amber-500/20 border border-amber-500/30 text-amber-800 dark:text-amber-300 shrink-0 mt-0.5">
          <AlertTriangle className="w-4 h-4" />
        </div>
        <div className="flex-1 text-xs">
          <div className="font-bold text-amber-950 dark:text-amber-200 mb-1">
            Misleading Content Advisory
          </div>
          <p className="text-amber-900 dark:text-amber-200/90 leading-relaxed mb-2">
            {warningReason ||
              'Claims in this article diverge significantly from verified independent sources or omit crucial qualifiers.'}
          </p>

          {affectedClaims.length > 0 && (
            <div className="mt-2 pt-2 border-t border-amber-500/25">
              <span className="font-semibold text-amber-950 dark:text-amber-200 block mb-1">
                Claims requiring caution:
              </span>
              <ul className="list-disc list-inside space-y-1 text-amber-900/90 dark:text-amber-200/85 italic">
                {affectedClaims.slice(0, 3).map((claim, idx) => (
                  <li key={idx} className="truncate">
                    "{claim}"
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="mt-2 text-[11px] text-amber-900/80 dark:text-amber-300/90 flex items-center space-x-1 font-medium">
            <Info className="w-3 h-3 inline shrink-0" />
            <span>CRED LEARN AI provides advisory assessments and will not block your browsing.</span>
          </div>
        </div>
      </div>
    </div>
  );
};
