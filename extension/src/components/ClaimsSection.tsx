import React, { useState } from 'react';
import { Layers } from 'lucide-react';
import { ClaimAnalysis } from '../types';
import { ClaimCard } from './ClaimCard';

interface ClaimsSectionProps {
  claims: ClaimAnalysis[];
}

export const ClaimsSection: React.FC<ClaimsSectionProps> = ({ claims }) => {
  const [filter, setFilter] = useState<string>('all');

  const filteredClaims = claims.filter((claim) => {
    if (filter === 'all') return true;
    if (filter === 'supported') return claim.classification === 'Supported by evidence';
    if (filter === 'contradicted') return claim.classification === 'Contradicted by evidence';
    if (filter === 'context')
      return (
        claim.classification === 'Partially supported' ||
        claim.classification === 'Misleading or missing context'
      );
    if (filter === 'unverified') return claim.classification === 'Unverified / insufficient evidence';
    return true;
  });

  return (
    <div className="mb-3.5">
      {/* Section Header */}
      <div className="flex items-center justify-between mb-2.5 px-0.5">
        <div className="flex items-center space-x-2">
          <div className="p-1.5 rounded-xl bg-sky-500/15 border border-sky-500/25 text-sky-700 dark:text-sky-300">
            <Layers className="w-4 h-4" />
          </div>
          <h2 className="font-bold text-xs text-slate-900 dark:text-white">
            Claim-by-Claim Breakdown
          </h2>
        </div>
        <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full glass-subcard text-slate-700 dark:text-slate-300">
          {claims.length} claims
        </span>
      </div>

      {/* Filter Pills */}
      <div className="flex items-center space-x-1.5 overflow-x-auto pb-2 mb-2 scrollbar-none text-[11px] font-semibold">
        <button
          onClick={() => setFilter('all')}
          className={`tactile px-3 py-1 rounded-full whitespace-nowrap border ${
            filter === 'all'
              ? 'bg-slate-900 text-white border-slate-900 dark:bg-white dark:text-slate-900 dark:border-white shadow-xs'
              : 'glass-subcard text-slate-700 dark:text-slate-300 hover:border-sky-400/50'
          }`}
        >
          All ({claims.length})
        </button>

        <button
          onClick={() => setFilter('supported')}
          className={`tactile px-3 py-1 rounded-full whitespace-nowrap border flex items-center space-x-1.5 ${
            filter === 'supported'
              ? 'bg-emerald-600 text-white border-emerald-600 shadow-xs'
              : 'glass-subcard text-emerald-800 dark:text-emerald-300 hover:border-emerald-400/50'
          }`}
        >
          <span className={`w-1.5 h-1.5 rounded-full ${filter === 'supported' ? 'bg-white' : 'bg-emerald-500'}`} />
          <span>Supported</span>
        </button>

        <button
          onClick={() => setFilter('contradicted')}
          className={`tactile px-3 py-1 rounded-full whitespace-nowrap border flex items-center space-x-1.5 ${
            filter === 'contradicted'
              ? 'bg-rose-600 text-white border-rose-600 shadow-xs'
              : 'glass-subcard text-rose-800 dark:text-rose-300 hover:border-rose-400/50'
          }`}
        >
          <span className={`w-1.5 h-1.5 rounded-full ${filter === 'contradicted' ? 'bg-white' : 'bg-rose-500'}`} />
          <span>Contradicted</span>
        </button>

        <button
          onClick={() => setFilter('context')}
          className={`tactile px-3 py-1 rounded-full whitespace-nowrap border flex items-center space-x-1.5 ${
            filter === 'context'
              ? 'bg-amber-600 text-white border-amber-600 shadow-xs'
              : 'glass-subcard text-amber-800 dark:text-amber-300 hover:border-amber-400/50'
          }`}
        >
          <span className={`w-1.5 h-1.5 rounded-full ${filter === 'context' ? 'bg-white' : 'bg-amber-500'}`} />
          <span>Context</span>
        </button>

        <button
          onClick={() => setFilter('unverified')}
          className={`tactile px-3 py-1 rounded-full whitespace-nowrap border flex items-center space-x-1.5 ${
            filter === 'unverified'
              ? 'bg-slate-700 text-white border-slate-700 shadow-xs'
              : 'glass-subcard text-slate-700 dark:text-slate-300 hover:border-slate-400/50'
          }`}
        >
          <span className={`w-1.5 h-1.5 rounded-full ${filter === 'unverified' ? 'bg-white' : 'bg-slate-400'}`} />
          <span>Unverified</span>
        </button>
      </div>

      {/* Claims List */}
      {filteredClaims.length > 0 ? (
        <div className="animate-fadeIn">
          {filteredClaims.map((claim, idx) => (
            <ClaimCard
              key={`${claim.claim_id || idx}-${claim.claim_text.slice(0, 48)}`}
              claim={claim}
              index={idx}
            />
          ))}
        </div>
      ) : (
        <div className="p-6 text-center text-xs text-slate-600 dark:text-slate-300 glass-card rounded-2xl animate-fadeIn">
          No claims match the selected filter.
        </div>
      )}
    </div>
  );
};
