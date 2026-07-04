export default function VerdictCard({ verdict }) {
  if (!verdict) return null;

  const cfg = {
    auto_approved: { label: "Auto-Approved", color: "bg-green-600", textColor: "text-green-600" },
    flagged_for_review: { label: "Flagged for Review", color: "bg-amber-600", textColor: "text-amber-600" },
    auto_rejected: { label: "Auto-Rejected", color: "bg-red-600", textColor: "text-red-600" },
  }[verdict.status] || { label: verdict.status, color: "bg-gray-500", textColor: "text-gray-500" };

  const formatCategory = (cat) => {
    return (cat || "").replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase());
  };

  const formatNdviDelta = (delta) => {
    if (delta == null) return "—";
    const pct = (delta * 100).toFixed(1);
    return delta < 0 ? `↓ ${Math.abs(pct)}%` : `↑ ${pct}%`;
  };

  const confPct = Math.round((verdict.gemma_confidence || 0) * 100);
  const score = verdict.corroboration_score || 0;
  
  let scoreColor = "text-amber-600";
  if (score >= 0.75) scoreColor = "text-green-600";
  else if (score <= 0.25) scoreColor = "text-red-600";

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mt-6">
      <h2 className="text-xl font-bold text-gray-900 mb-6">Claim Result</h2>

      <div className={`inline-flex items-center gap-2 px-3 py-1 rounded-full text-sm font-semibold text-white ${cfg.color} mb-6`}>
        <span className="w-2 h-2 rounded-full bg-white opacity-80"></span>
        <span>{cfg.label}</span>
      </div>

      <div className="space-y-4">
        <div className="flex justify-between items-center py-2 border-b border-gray-100">
          <span className="text-gray-500 text-sm font-medium uppercase tracking-wider">Damage Category</span>
          <span className="font-semibold text-gray-900">{formatCategory(verdict.gemma_damage_category)}</span>
        </div>

        <div className="flex justify-between items-center py-2 border-b border-gray-100">
          <span className="text-gray-500 text-sm font-medium uppercase tracking-wider">AI Confidence</span>
          <div className="flex items-center gap-3">
            <span className="font-semibold text-gray-900">{confPct}%</span>
            <div className="w-24 h-2 bg-gray-100 rounded-full overflow-hidden">
              <div className="h-full bg-blue-500" style={{ width: `${confPct}%` }}></div>
            </div>
          </div>
        </div>

        <div className="flex justify-between items-center py-2 border-b border-gray-100">
          <span className="text-gray-500 text-sm font-medium uppercase tracking-wider">NDVI Change</span>
          <span className="font-semibold text-gray-900">{formatNdviDelta(verdict.ndvi_delta_pct)}</span>
        </div>

        <div className="flex justify-between items-center py-2 border-b border-gray-100">
          <span className="text-gray-500 text-sm font-medium uppercase tracking-wider">Corroboration Score</span>
          <span className={`font-bold text-xl ${scoreColor}`}>{score.toFixed(2)}</span>
        </div>
      </div>

      <div className="mt-6 p-4 bg-gray-50 rounded-lg text-sm text-gray-700 leading-relaxed">
        {verdict.verdict_reasoning}
      </div>
    </div>
  );
}
