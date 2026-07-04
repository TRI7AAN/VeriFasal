import { useState, useRef, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { apiClient } from '../api/client';

export default function ClaimCaptureForm({ onVerdict }) {
  const { user } = useAuth();
  
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [lat, setLat] = useState('');
  const [lng, setLng] = useState('');
  const [geoStatus, setGeoStatus] = useState('Detecting location...');
  const [geoOk, setGeoOk] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');

  const fileInputRef = useRef(null);
  const dropRef = useRef(null);

  // Plot coords map to pre-fill on geolocation failure
  const [plotCoords, setPlotCoords] = useState(null);

  useEffect(() => {
    // Load plot coords for fallback
    apiClient("/get-plots").then(({ data }) => {
      const p = data.find(p => p.plot_id === user.plot_id);
      if (p) {
        setPlotCoords({ lat: p.latitude, lng: p.longitude });
      }
    }).catch(console.error);
  }, [user.plot_id]);

  useEffect(() => {
    if (!navigator.geolocation) {
      setGeoStatus('Geolocation not supported — using plot coordinates');
      setGeoOk(false);
      return;
    }
    
    setGeoStatus('Detecting GPS position…');
    setGeoOk(false);
    
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLat(pos.coords.latitude.toFixed(6));
        setLng(pos.coords.longitude.toFixed(6));
        setGeoStatus(`GPS fix (±${Math.round(pos.coords.accuracy)}m)`);
        setGeoOk(true);
      },
      (err) => {
        setGeoStatus('GPS unavailable — using plot coordinates as fallback');
        setGeoOk(false);
        if (plotCoords) {
          setLat(plotCoords.lat);
          setLng(plotCoords.lng);
        }
      },
      { enableHighAccuracy: true, timeout: 8000 }
    );
  }, [plotCoords]);

  const handleFile = (selectedFile) => {
    if (!selectedFile) return;
    if (selectedFile.size > 8 * 1024 * 1024) {
      setError("Image is too large (max 8 MB). Please choose a smaller file.");
      return;
    }
    setError('');
    setFile(selectedFile);
    
    const reader = new FileReader();
    reader.onload = (e) => setPreview(e.target.result);
    reader.readAsDataURL(selectedFile);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    if (dropRef.current) dropRef.current.classList.add("border-green-500", "bg-green-50");
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    if (dropRef.current) dropRef.current.classList.remove("border-green-500", "bg-green-50");
  };

  const handleDrop = (e) => {
    e.preventDefault();
    if (dropRef.current) dropRef.current.classList.remove("border-green-500", "bg-green-50");
    if (e.dataTransfer.files?.length) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  const handleSubmit = async () => {
    setError('');
    if (!file) {
      setError("Please upload a photo.");
      return;
    }
    const numLat = parseFloat(lat);
    const numLng = parseFloat(lng);
    if (isNaN(numLat) || isNaN(numLng)) {
      setError("Coordinates are missing. Please allow location access or enter coordinates manually.");
      return;
    }

    setIsSubmitting(true);
    onVerdict(null); // Clear previous verdict

    const fd = new FormData();
    fd.append("plot_id", user.plot_id);
    fd.append("latitude", numLat);
    fd.append("longitude", numLng);
    fd.append("captured_at", new Date().toISOString());
    fd.append("image", file);

    try {
      const { data } = await apiClient("/submit-claim", { body: fd });
      onVerdict(data);
      // Reset form
      setFile(null);
      setPreview(null);
    } catch (err) {
      setError(`Submission failed: ${err}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  const isReady = file && lat && lng;

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 md:p-8 max-w-2xl mx-auto mt-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-2">Submit Damage Claim</h1>
      <p className="text-gray-500 mb-6">
        Upload a photo of your damaged crop field. Location and satellite data will be used to verify your claim automatically.
      </p>

      {error && (
        <div className="mb-6 p-4 bg-red-50 text-red-700 rounded-lg text-sm border border-red-200">
          {error}
        </div>
      )}

      <div className="space-y-6">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">Crop Damage Photo</label>
          <div 
            ref={dropRef}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onClick={() => !preview && fileInputRef.current?.click()}
            className={`border-2 border-dashed rounded-xl overflow-hidden relative transition-colors ${preview ? 'border-gray-200' : 'border-gray-300 hover:border-gray-400 cursor-pointer bg-gray-50 flex items-center justify-center min-h-[200px]'}`}
          >
            <input 
              type="file" 
              className="hidden" 
              ref={fileInputRef}
              accept="image/jpeg,image/png,image/webp,image/heic"
              onChange={(e) => handleFile(e.target.files[0])}
            />
            {preview ? (
              <div className="relative group w-full">
                <img src={preview} alt="Crop preview" className="w-full h-auto max-h-[400px] object-cover" />
                <div className="absolute inset-0 bg-black/50 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                  <button 
                    onClick={(e) => { e.stopPropagation(); setFile(null); setPreview(null); }}
                    className="bg-white text-gray-900 px-4 py-2 rounded-lg text-sm font-medium shadow"
                  >
                    Remove Photo
                  </button>
                </div>
              </div>
            ) : (
              <div className="text-center p-6 text-gray-500 pointer-events-none">
                <div className="text-3xl mb-2">📷</div>
                <div className="text-sm font-medium text-gray-900">Tap to upload <span className="font-normal text-gray-500">or drag & drop</span></div>
                <div className="text-xs mt-1">JPEG / PNG / WebP — max 8 MB</div>
              </div>
            )}
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">GPS Coordinates</label>
          <div className="grid grid-cols-2 gap-4 mb-2">
            <div>
              <label className="block text-xs text-gray-500 mb-1">Latitude</label>
              <input 
                type="number" 
                step="0.000001" 
                value={lat} 
                onChange={e => setLat(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-1 focus:ring-green-500 outline-none text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-gray-500 mb-1">Longitude</label>
              <input 
                type="number" 
                step="0.000001" 
                value={lng} 
                onChange={e => setLng(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-1 focus:ring-green-500 outline-none text-sm"
              />
            </div>
          </div>
          <div className={`text-xs flex items-center gap-1.5 ${geoOk ? 'text-green-600' : 'text-gray-500'}`}>
            <span className={`w-2 h-2 rounded-full ${geoOk ? 'bg-green-500' : 'bg-gray-400 border border-gray-500 bg-transparent'}`}></span>
            {geoStatus}
          </div>
        </div>

        <button 
          onClick={handleSubmit}
          disabled={!isReady || isSubmitting}
          className="w-full py-3 px-4 bg-green-600 hover:bg-green-700 text-white font-medium rounded-lg shadow transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
          {isSubmitting && <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>}
          {isSubmitting ? 'Analysing with Gemma 4 & satellite data…' : 'Analyse & Submit Claim'}
        </button>
      </div>
    </div>
  );
}
