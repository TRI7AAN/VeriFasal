import { useState, useEffect } from 'react';
import { apiClient } from '../api/client';
import PlotMap from '../components/PlotMap';
import ClaimDetailPanel from '../components/ClaimDetailPanel';

export default function ReviewerDashboard() {
  const [plots, setPlots] = useState([]);
  const [claims, setClaims] = useState([]);
  const [activePlotId, setActivePlotId] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  const fetchDashboardData = async () => {
    try {
      const [plotsRes, claimsRes] = await Promise.all([
        apiClient('/get-plots'),
        apiClient('/get-claims')
      ]);
      setPlots(plotsRes.data);
      setClaims(claimsRes.data);
    } catch (err) {
      console.error("Dashboard load error:", err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
    const interval = setInterval(fetchDashboardData, 30000);
    return () => clearInterval(interval);
  }, []);

  const latestClaimForPlot = (plotId) => {
    return claims.find(c => c.plot_id === plotId) || null;
  };

  return (
    <div className="flex flex-col md:flex-row flex-1 overflow-hidden">
      
      {/* Map Column */}
      <div className="flex-1 relative min-h-[320px] md:min-h-0 z-0">
        {isLoading && (
          <div className="absolute inset-0 z-[500] bg-white/70 flex items-center justify-center text-gray-500 font-medium">
            <div className="w-6 h-6 border-2 border-gray-300 border-t-gray-600 rounded-full animate-spin mr-3"></div>
            Loading map…
          </div>
        )}
        <PlotMap 
          plots={plots} 
          latestClaimForPlot={latestClaimForPlot} 
          onSelectPlot={setActivePlotId} 
          activePlotId={activePlotId}
        />
      </div>

      {/* Right Column (List + Detail) */}
      <div className="w-full md:w-[400px] flex-shrink-0 flex flex-col border-l border-gray-200 bg-white relative z-10">
        
        {/* Plot List */}
        <div className="border-b border-gray-200 flex-shrink-0 flex flex-col max-h-[220px]">
          <div className="px-4 py-2.5 text-[11px] font-semibold uppercase tracking-wider text-gray-500 bg-gray-50 border-b border-gray-200 sticky top-0 z-10">
            All Plots
          </div>
          <div className="overflow-y-auto">
            {plots.map(plot => {
              const claim = latestClaimForPlot(plot.plot_id);
              const verdict = claim ? claim.status : "no_claim";
              
              const colorClass = {
                auto_approved: "bg-green-600",
                flagged_for_review: "bg-amber-600",
                auto_rejected: "bg-red-600",
                no_claim: "bg-gray-500"
              }[verdict] || "bg-gray-500";

              const label = {
                auto_approved: "Auto-Approved",
                flagged_for_review: "Flagged for Review",
                auto_rejected: "Auto-Rejected",
                no_claim: "No Claim"
              }[verdict] || verdict;

              return (
                <div 
                  key={plot.plot_id}
                  onClick={() => setActivePlotId(plot.plot_id)}
                  className={`flex items-center px-4 py-3 border-b border-gray-100 cursor-pointer transition-colors ${activePlotId === plot.plot_id ? 'bg-blue-50' : 'hover:bg-gray-50'}`}
                >
                  <div className={`w-3 h-3 rounded-full mr-3 shrink-0 ${colorClass}`}></div>
                  <div className="flex-1 min-w-0">
                    <div className={`text-sm font-medium truncate ${activePlotId === plot.plot_id ? 'text-blue-900' : 'text-gray-900'}`}>
                      {plot.farmer_name}
                    </div>
                    <div className={`text-xs truncate ${activePlotId === plot.plot_id ? 'text-blue-700' : 'text-gray-500'}`}>
                      {plot.plot_id} · {label}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Detail Panel */}
        <div className="flex-1 overflow-y-auto p-4 bg-gray-50">
          <ClaimDetailPanel 
            plotId={activePlotId} 
            plot={plots.find(p => p.plot_id === activePlotId)} 
            claimSummary={latestClaimForPlot(activePlotId)}
          />
        </div>
      </div>
    </div>
  );
}
