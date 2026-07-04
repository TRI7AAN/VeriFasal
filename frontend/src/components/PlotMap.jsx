import { useEffect } from 'react';
import { MapContainer, TileLayer, CircleMarker, Tooltip, useMap } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';

// Helper component to auto-fit map bounds to markers
function MapBoundsFitter({ plots }) {
  const map = useMap();
  useEffect(() => {
    if (plots && plots.length > 0) {
      const bounds = plots.map(p => [p.latitude, p.longitude]);
      map.fitBounds(bounds, { padding: [40, 40] });
    }
  }, [plots, map]);
  return null;
}

export default function PlotMap({ plots, latestClaimForPlot, onSelectPlot, activePlotId }) {
  
  const getVerdictColor = (verdict) => {
    return {
      auto_approved: "#16a34a",
      flagged_for_review: "#d97706",
      auto_rejected: "#dc2626",
      no_claim: "#6b7280",
    }[verdict] || "#6b7280";
  };

  const getVerdictLabel = (verdict) => {
    return {
      auto_approved: "Auto-Approved",
      flagged_for_review: "Flagged for Review",
      auto_rejected: "Auto-Rejected",
      no_claim: "No Claim",
    }[verdict] || verdict;
  };

  return (
    <div className="w-full h-full min-h-[320px]">
      <MapContainer 
        center={[23.0, 87.8]} 
        zoom={8} 
        style={{ height: '100%', width: '100%' }}
        zoomControl={true}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          maxZoom={18}
        />
        
        {plots.map(plot => {
          const claim = latestClaimForPlot(plot.plot_id);
          const verdict = claim ? claim.status : "no_claim";
          const color = getVerdictColor(verdict);
          const isActive = activePlotId === plot.plot_id;

          return (
            <CircleMarker
              key={plot.plot_id}
              center={[plot.latitude, plot.longitude]}
              radius={isActive ? 16 : 14}
              pathOptions={{
                fillColor: color,
                fillOpacity: 0.85,
                color: isActive ? "#000" : "#fff",
                weight: isActive ? 4 : 3,
              }}
              eventHandlers={{
                click: () => onSelectPlot(plot.plot_id)
              }}
            >
              <Tooltip direction="top" offset={[0, -10]}>
                <strong>{plot.farmer_name}</strong><br/>
                {plot.plot_id}<br/>
                {getVerdictLabel(verdict)}
              </Tooltip>
            </CircleMarker>
          );
        })}

        <MapBoundsFitter plots={plots} />
      </MapContainer>
    </div>
  );
}
