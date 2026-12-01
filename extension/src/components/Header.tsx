import React from 'react';
import { Moon, Sun, History, Settings as SettingsIcon } from 'lucide-react';

interface HeaderProps {
  theme: 'light' | 'dark' | 'system';
  resolvedDarkMode: boolean;
  onToggleTheme: () => void;
  isDemoMode: boolean;
  engineName: string;
  isBackendHealthy: boolean;
  onOpenHistory: () => void;
  onOpenSettings: () => void;
  historyCount: number;
}

export const Header: React.FC<HeaderProps> = ({
  theme,
  resolvedDarkMode,
  onToggleTheme,
  isDemoMode,
  engineName,
  isBackendHealthy,
  onOpenHistory,
  onOpenSettings,
  historyCount,
}) => {
  return (
    <header className="sticky top-0 z-30 glass-bar border-b px-3.5 py-2.5 transition-colors duration-200">
      <div className="flex items-center justify-between gap-2">
        {/* Brand */}
        <div className="flex items-center space-x-2.5 min-w-0">
          <img
            src="/icons/logo.png"
            alt="CRED LEARN AI Logo"
            className="w-9 h-9 object-contain shrink-0 drop-shadow-xs"
          />
          <div className="min-w-0">
            <div className="flex items-center space-x-1.5">
              <span className="font-bold text-[15px] tracking-tight text-slate-900 dark:text-white truncate">
                CRED LEARN
              </span>
              <span className="text-[10px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded-md bg-gradient-to-r from-sky-500/20 to-emerald-500/20 border border-sky-400/30 text-sky-800 dark:text-sky-200">
                ai
              </span>
            </div>
            <div className="text-[11px] font-semibold bg-gradient-to-r from-sky-700 to-emerald-700 dark:from-sky-300 dark:to-emerald-300 bg-clip-text text-transparent leading-tight">
              Learn Smarter. Trust Deeper.
            </div>
            <div className="flex items-center space-x-1.5 text-[10px] text-slate-600 dark:text-slate-400 mt-0.5">
              <span
                className={`inline-block w-1.5 h-1.5 rounded-full ${
                  isBackendHealthy
                    ? 'bg-emerald-500 shadow-[0_0_6px_rgba(16,185,129,0.7)]'
                    : 'bg-rose-500 shadow-[0_0_6px_rgba(244,63,94,0.7)]'
                }`}
              />
              <span className="truncate max-w-[140px]">
                {isDemoMode ? 'Demonstration Mode' : isBackendHealthy ? engineName : 'Backend Offline'}
              </span>
            </div>
          </div>
        </div>

        {/* Action Controls */}
        <div className="flex items-center space-x-1 shrink-0">
          {/* History Button */}
          <button
            onClick={onOpenHistory}
            title="Analysis History"
            className="tactile relative p-2 rounded-xl glass-subcard text-slate-700 dark:text-slate-200 hover:border-sky-400/50 focus:outline-none focus:ring-2 focus:ring-sky-400/40"
            aria-label="Analysis History"
          >
            <History className="w-4 h-4" />
            {historyCount > 0 && (
              <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-gradient-to-r from-sky-500 to-emerald-500 text-white text-[9px] font-bold flex items-center justify-center shadow-xs">
                {historyCount > 9 ? '9+' : historyCount}
              </span>
            )}
          </button>

          {/* Theme Quick Toggle Button */}
          <button
            onClick={onToggleTheme}
            title={
              theme === 'system'
                ? `System Mode (${resolvedDarkMode ? 'Dark' : 'Light'}) • Click to switch`
                : resolvedDarkMode
                ? 'Dark Mode Active • Click for Light Mode'
                : 'Light Mode Active • Click for Dark Mode'
            }
            className={`tactile py-1.5 px-2.5 rounded-xl glass-subcard flex items-center space-x-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-sky-400/40 ${
              resolvedDarkMode ? 'text-amber-300' : 'text-slate-700'
            }`}
            aria-label="Toggle theme"
          >
            {resolvedDarkMode ? (
              <Sun className="w-3.5 h-3.5 text-amber-400" />
            ) : (
              <Moon className="w-3.5 h-3.5 text-sky-700" />
            )}
            <span className="text-[11px] font-bold">{resolvedDarkMode ? 'Dark' : 'Light'}</span>
            {theme === 'system' && (
              <span className="w-1.5 h-1.5 rounded-full bg-sky-500" title="System mode active" />
            )}
          </button>

          {/* Settings Button */}
          <button
            onClick={onOpenSettings}
            title="Settings & API Status"
            className="tactile p-2 rounded-xl glass-subcard text-slate-700 dark:text-slate-200 hover:border-sky-400/50 focus:outline-none focus:ring-2 focus:ring-sky-400/40"
            aria-label="Settings"
          >
            <SettingsIcon className="w-4 h-4" />
          </button>
        </div>
      </div>
    </header>
  );
};
