import React from 'react';
import { Sparkles, CheckCircle2, AlertOctagon, AlertTriangle, HelpCircle } from 'lucide-react';
import { DemoItem } from '../types';

interface DemoSelectorProps {
  demos: DemoItem[];
  selectedDemoId?: string;
  onSelectDemo: (demoId: string) => void;
  isLoading: boolean;
}

export const DemoSelector: React.FC<DemoSelectorProps> = ({
  demos,
  selectedDemoId,
  onSelectDemo,
  isLoading,
}) => {
  const getDemoIcon = (type: string) => {
    switch (type) {
      case 'verified':
        return <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400 shrink-0 mt-0.5" />;
      case 'misleading':
        return <AlertOctagon className="w-3.5 h-3.5 text-rose-600 dark:text-rose-400 shrink-0 mt-0.5" />;
      case 'missing_context':
        return <AlertTriangle className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />;
      default:
        return <HelpCircle className="w-3.5 h-3.5 text-slate-500 dark:text-slate-400 shrink-0 mt-0.5" />;
    }
  };

  return (
    <div className="glass-card rounded-2xl p-3.5 mb-3.5">
      <div className="flex items-center space-x-1.5 text-xs font-bold text-slate-900 dark:text-white mb-1.5">
        <Sparkles className="w-3.5 h-3.5 text-sky-600 dark:text-sky-400" />
        <span>Demonstration &amp; Test Scenarios</span>
      </div>
      <p className="text-[11px] text-slate-600 dark:text-slate-300 mb-2.5 leading-relaxed">
        Test CRED LEARN AI immediately with authenticated real-world fact patterns:
      </p>

      <div className="grid grid-cols-2 gap-2">
        {demos.map((d) => {
          const isSelected = selectedDemoId === d.id;
          return (
            <button
              key={d.id}
              onClick={() => onSelectDemo(d.id)}
              disabled={isLoading}
              className={`tactile text-left p-2.5 rounded-xl text-[11px] font-medium border flex items-start space-x-2 focus:outline-none focus:ring-2 focus:ring-sky-400/40 disabled:opacity-50 ${
                isSelected
                  ? 'glass-card border-sky-500/70 dark:border-sky-400/60 text-slate-950 dark:text-white ring-1 ring-sky-400/40 font-semibold'
                  : 'glass-subcard text-slate-700 dark:text-slate-200 hover:border-sky-400/40'
              }`}
            >
              {getDemoIcon(d.type)}
              <span className="line-clamp-2 leading-tight">{d.label}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
};
