import React, { useState, useEffect } from 'react';
import { Settings, X, ShieldCheck, Check, RefreshCw, Sun, Moon, Monitor } from 'lucide-react';
import { getBackendUrl, checkHealth } from '../services/api';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  onRefreshHealth: () => void;
  theme: 'light' | 'dark' | 'system';
  onSelectTheme: (theme: 'light' | 'dark' | 'system') => void;
}

export const SettingsModal: React.FC<SettingsModalProps> = ({
  isOpen,
  onClose,
  onRefreshHealth,
  theme,
  onSelectTheme,
}) => {
  const [backendUrl, setBackendUrl] = useState('http://localhost:8000/api');
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [isChecking, setIsChecking] = useState(false);
  const [healthInfo, setHealthInfo] = useState<{ healthy: boolean; geminiActive: boolean; mode: string } | null>(null);

  useEffect(() => {
    if (isOpen) {
      getBackendUrl().then(setBackendUrl);
      testConnection();
    }
  }, [isOpen]);

  const testConnection = async () => {
    setIsChecking(true);
    const res = await checkHealth();
    setHealthInfo(res);
    setIsChecking(false);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    await chrome.storage.local.set({ customBackendUrl: backendUrl.trim() });
    setSavedSuccess(true);
    setTimeout(() => setSavedSuccess(false), 2000);
    testConnection();
    onRefreshHealth();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/45 backdrop-blur-sm flex items-center justify-center p-3 animate-fadeIn">
      <div className="glass-modal rounded-2xl w-full max-w-sm max-h-[85vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-slate-200/60 dark:border-white/10">
          <div className="flex items-center space-x-2">
            <Settings className="w-4 h-4 text-sky-600 dark:text-sky-400" />
            <h3 className="font-bold text-sm text-slate-900 dark:text-white">CRED LEARN AI Settings</h3>
          </div>
          <button
            onClick={onClose}
            className="tactile p-1.5 rounded-lg glass-subcard text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
            aria-label="Close"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Content */}
        <div className="p-4 space-y-4 text-xs overflow-y-auto">
          {/* Appearance / Theme Mode Selector */}
          <div className="p-3 rounded-xl glass-subcard">
            <div className="flex items-center justify-between mb-2">
              <span className="font-bold text-slate-900 dark:text-white">
                Appearance / Theme
              </span>
              <span className="text-[10px] uppercase font-bold text-sky-800 dark:text-sky-200 bg-sky-500/15 border border-sky-500/30 px-2 py-0.5 rounded-full">
                {theme}
              </span>
            </div>

            <div className="grid grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => onSelectTheme('light')}
                className={`tactile py-2 px-2 rounded-xl border flex flex-col items-center justify-center space-y-1.5 ${
                  theme === 'light'
                    ? 'glass-card border-sky-500/70 text-sky-800 dark:text-sky-200 ring-1 ring-sky-400/50 font-bold'
                    : 'glass-subcard text-slate-600 dark:text-slate-300 hover:border-sky-400/40'
                }`}
              >
                <Sun className="w-4 h-4 text-amber-500" />
                <span className="text-[11px]">Light</span>
              </button>

              <button
                type="button"
                onClick={() => onSelectTheme('dark')}
                className={`tactile py-2 px-2 rounded-xl border flex flex-col items-center justify-center space-y-1.5 ${
                  theme === 'dark'
                    ? 'glass-card border-sky-500/70 text-sky-800 dark:text-sky-200 ring-1 ring-sky-400/50 font-bold'
                    : 'glass-subcard text-slate-600 dark:text-slate-300 hover:border-sky-400/40'
                }`}
              >
                <Moon className="w-4 h-4 text-sky-400" />
                <span className="text-[11px]">Dark</span>
              </button>

              <button
                type="button"
                onClick={() => onSelectTheme('system')}
                className={`tactile py-2 px-2 rounded-xl border flex flex-col items-center justify-center space-y-1.5 ${
                  theme === 'system'
                    ? 'glass-card border-sky-500/70 text-sky-800 dark:text-sky-200 ring-1 ring-sky-400/50 font-bold'
                    : 'glass-subcard text-slate-600 dark:text-slate-300 hover:border-sky-400/40'
                }`}
              >
                <Monitor className="w-4 h-4 text-emerald-500" />
                <span className="text-[11px]">System</span>
              </button>
            </div>

            <p className="mt-2 text-[10px] text-slate-600 dark:text-slate-400 leading-normal">
              {theme === 'system'
                ? 'Matches your computer OS theme automatically.'
                : theme === 'dark'
                ? 'Dark glass theme enabled — reduces glare in low-light environments.'
                : 'Light glass theme enabled — high contrast crisp layout.'}
            </p>
          </div>

          {/* Connection Status */}
          <div className="p-3 rounded-xl glass-subcard">
            <div className="flex items-center justify-between mb-1.5">
              <span className="font-bold text-slate-900 dark:text-white">Backend Connection</span>
              <button
                onClick={testConnection}
                disabled={isChecking}
                className="tactile text-[11px] font-semibold text-sky-700 dark:text-sky-300 hover:underline flex items-center space-x-1"
              >
                <RefreshCw className={`w-3 h-3 ${isChecking ? 'animate-spin' : ''}`} />
                <span>Test</span>
              </button>
            </div>
            <div className="flex items-center space-x-2">
              <span className={`w-2.5 h-2.5 rounded-full ${healthInfo?.healthy ? 'bg-emerald-500' : 'bg-rose-500'}`} />
              <span className="text-slate-800 dark:text-slate-200 font-semibold">
                {healthInfo?.healthy ? `Online: ${healthInfo.mode}` : 'Offline / Unreachable'}
              </span>
            </div>
            {healthInfo?.healthy && (
              <div className="mt-1 text-[11px] text-slate-600 dark:text-slate-400">
                AI Engine: {healthInfo.geminiActive ? 'Google Gemini Live LLM' : 'Demonstration & Heuristic Fact-Checker'}
              </div>
            )}
          </div>

          {/* Backend URL Form */}
          <form onSubmit={handleSave} className="space-y-2">
            <label className="block font-bold text-slate-900 dark:text-white">
              Backend API Endpoint
            </label>
            <div className="flex space-x-2">
              <input
                type="text"
                value={backendUrl}
                onChange={(e) => setBackendUrl(e.target.value)}
                placeholder="http://localhost:8000/api"
                className="flex-1 p-2.5 rounded-xl glass-subcard text-slate-900 dark:text-white text-xs focus:outline-none focus:ring-2 focus:ring-sky-400/50"
              />
              <button
                type="submit"
                className="tactile px-3.5 py-2 rounded-xl bg-gradient-to-r from-sky-600 to-emerald-600 hover:from-sky-500 hover:to-emerald-500 text-white font-semibold shadow-xs"
              >
                {savedSuccess ? <Check className="w-4 h-4" /> : 'Save'}
              </button>
            </div>
          </form>

          {/* Privacy & Safety Guarantee */}
          <div className="p-3 rounded-xl bg-sky-500/10 border border-sky-500/25 text-slate-800 dark:text-slate-200">
            <div className="flex items-center space-x-1.5 font-bold mb-1 text-sky-900 dark:text-sky-200">
              <ShieldCheck className="w-3.5 h-3.5 text-sky-600 dark:text-sky-400" />
              <span>Privacy &amp; Security Assurances</span>
            </div>
            <ul className="list-disc list-inside space-y-1 text-[11px] text-slate-700 dark:text-slate-300">
              <li>No unnecessary collection or tracking of browsing history.</li>
              <li>Webpage content is treated as untrusted input, never executable commands.</li>
              <li>Zero automated interference or blocking with your web browsing.</li>
              <li>Citations and evidence provenance are strictly preserved.</li>
            </ul>
          </div>
        </div>

        {/* Footer */}
        <div className="p-3 border-t border-slate-200/60 dark:border-white/10 text-center">
          <span className="text-[10px] text-slate-500 dark:text-slate-400">
            CRED LEARN AI v1.2.0 • Learn Smarter. Trust Deeper.
          </span>
        </div>
      </div>
    </div>
  );
};
