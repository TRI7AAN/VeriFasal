import { useState, useEffect } from 'react';
import { apiClient } from '../api/client';
import NdviChart from './NdviChart';

export default function ClaimDetailPanel({ plotId, plot, claimSummary }) {
  const [claimDetail, setClaimDetail] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!plotId) {
      setClaimDetail(null);
      return;
    }
    
    if (!claimSummary) {
      setClaimDetail(null);
      return;
    }

    let isMounted = true;
    setIsLoading(true);
    setError(null);

    apiClient(`/get-claim/${claimSummary.claim_id}`)
      .then(({ data }) => {
        if (isMounted) setClaimDetail(data);
      })
      .catch(err => {
        if (isMounted) setError(err);
      })
      .finally(() => {
        if (isMounted) setIsLoading(false);
      });

    return () => { isMounted = false; };
  }, [plotId, claimSummary]);

  if (!plotId) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-gray-500 text-center px-6 min-h-[160px]">
        <div className="text-4xl mb-3">🗺️</div>
        <div>Select a plot from the list or click a map pin to view claim details.</div>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full text-gray-500">
        <div className="w-6 h-6 border-2 border-gray-300 border-t-gray-600 rounded-full animate-spin mr-3"></div>
        Loading details…
      </div>
    );
  }

  if (!claimSummary || (!isLoading && !claimDetail && !error)) {
    return (
      <div className="h-full flex flex-col">
        <div className="flex justify-between items-start mb-4">
          <div>
            <h2 className="text-lg font-bold text-gray-900 leading-tight">{plot?.farmer_name || '—'}</h2>
            <div className="text-xs text-gray-500">{plot?.plot_id} · {plot?.crop_type}</div>
          </div>
        </div>
        <div className="flex-1 flex flex-col items-center justify-center text-gray-500 min-h-[120px] gap-2">
          <div className="text-3xl">📋</div>
          <div>No claims submitted for this plot yet.</div>
        </div>
      </div>
    );
  }

  const claim = claimDetail || claimSummary;
  const verdict = claim.status || 'processing';

  const verdictConfig = {
    auto_approved: { label: "Auto-Approved", color: "bg-green-600", textColor: "text-green-600" },
    flagged_for_review: { label: "Flagged for Review", color: "bg-amber-600", textColor: "text-amber-600" },
    auto_rejected: { label: "Auto-Rejected", color: "bg-red-600", textColor: "text-red-600" },
  }[verdict] || { label: verdict, color: "bg-gray-500", textColor: "text-gray-500" };

  const formatCategory = (cat) => {
    return (cat || "—").replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase());
  };

  const formatDate = (iso) => {
    if (!iso) return "—";
    try { 
      return new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }); 
    } catch { 
      return iso; 
    }
  };

  const formatNdviDelta = (delta) => {
    if (delta == null) return "—";
    const pct = (Math.abs(delta) * 100).toFixed(1);
    return delta < 0 ? `↓ ${pct}%` : `↑ ${pct}%`;
  };

  const confPct = Math.round((claim.gemma_confidence || 0) * 100);
  const score = (claim.corroboration_score || 0).toFixed(2);
  let scoreColor = "text-amber-600";
  if (claim.corroboration_score >= 0.75) scoreColor = "text-green-600";
  else if (claim.corroboration_score <= 0.25) scoreColor = "text-red-600";

  const imgFilename = claim.image_path ? claim.image_path.split(/[\\/]/).pop() : null;

  return (
    <div className="flex flex-col animate-in fade-in duration-200">
      <div className="flex justify-between items-start mb-4">
        <div>
          <h2 className="text-lg font-bold text-gray-900 leading-tight">{plot?.farmer_name || claim.plot_id}</h2>
          <div className="text-xs text-gray-500">{claim.plot_id} · {formatDate(claim.captured_at)}</div>
        </div>
        <div className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs font-semibold text-white ${verdictConfig.color} ml-2 shrink-0`}>
          <span className="w-1.5 h-1.5 rounded-full bg-white opacity-80"></span>
          <span>{verdictConfig.label}</span>
        </div>
      </div>

      <div className="w-full h-[180px] bg-gray-200 rounded-xl overflow-hidden flex items-center justify-center mb-4">
        {imgFilename ? (
          <img src={`/claim-image/${imgFilename}`} alt="Crop damage" className="w-full h-full object-cover" />
        ) : (
          <div className="text-sm text-gray-500">No photo available</div>
        )}
      </div>

      <div className="grid grid-cols-2 gap-3 mb-4">
        <div className="bg-white border border-gray-200 rounded-lg p-3">
          <div className="text-[11px] uppercase tracking-wider text-gray-500 font-semibold">AI Confidence</div>
          <div className="text-lg font-bold text-green-600 mt-1">{confPct}%</div>
        </div>
        <div className="bg-white border border-gray-200 rounded-lg p-3">
          <div className="text-[11px] uppercase tracking-wider text-gray-500 font-semibold">Corroboration</div>
          <div className={`text-lg font-bold mt-1 ${scoreColor}`}>{score}</div>
        </div>
        <div className="bg-white border border-gray-200 rounded-lg p-3 col-span-2">
          <div className="text-[11px] uppercase tracking-wider text-gray-500 font-semibold">Damage Category (Gemma 4)</div>
          <div className="text-[15px] font-bold text-gray-900 mt-1">{formatCategory(claim.gemma_damage_category)}</div>
        </div>
      </div>

      {claim.gemma_notes && (
        <div className="mb-4">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-gray-500 mb-2">Model Notes</div>
          <div className="bg-gray-100 rounded-lg p-3 text-sm text-gray-700 leading-relaxed">
            {claim.gemma_notes}
          </div>
        </div>
      )}

      {claimDetail?.ndvi_series && (
        <div className="mb-4">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-gray-500 mb-2">NDVI Trend (Satellite)</div>
          <div className="h-[160px] relative mb-1">
            <NdviChart series={claimDetail.ndvi_series} capturedAt={claim.captured_at} />
          </div>
          <div className="text-right text-[11px] text-gray-500">
            Source: Sentinel-2 · NDVI = (NIR−Red)/(NIR+Red)
          </div>
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 mb-4">
        <div className="bg-white border border-gray-200 rounded-lg p-3">
          <div className="text-[11px] uppercase tracking-wider text-gray-500 font-semibold">NDVI Baseline</div>
          <div className="text-base font-bold text-gray-900 mt-1">{claim.ndvi_baseline != null ? claim.ndvi_baseline.toFixed(3) : "—"}</div>
        </div>
        <div className="bg-white border border-gray-200 rounded-lg p-3">
          <div className="text-[11px] uppercase tracking-wider text-gray-500 font-semibold">NDVI Change</div>
          <div className={`text-base font-bold mt-1 ${(claim.ndvi_delta_pct||0) < -0.1 ? 'text-red-600' : 'text-green-600'}`}>
            {formatNdviDelta(claim.ndvi_delta_pct)}
          </div>
        </div>
      </div>

      <div>
        <div className="text-[11px] font-semibold uppercase tracking-wider text-gray-500 mb-2">Verdict Reasoning</div>
        <div className="bg-gray-100 rounded-lg p-3 text-sm text-gray-700 leading-relaxed">
          {claim.verdict_reasoning || "—"}
        </div>
      </div>

      <div className="mt-4 pt-4 border-t border-gray-200 text-xs text-gray-400 pb-2">
        Claim ID: {claim.claim_id}<br/>
        Submitted: {formatDate(claim.submitted_at)}
      </div>
    </div>
  );
}
