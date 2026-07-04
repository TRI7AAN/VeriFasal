import { Link } from 'react-router-dom';

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center p-6 text-center">
      <div className="max-w-2xl w-full bg-white p-12 rounded-2xl shadow-sm border border-gray-200">
        <h1 className="text-5xl font-bold tracking-tight text-gray-900 mb-4">
          Veri<span className="text-green-600">Fasal</span>
        </h1>
        <p className="text-xl text-gray-600 mb-10">
          AI-powered crop insurance corroboration under PMFBY. 
          Upload geotagged field photos to instantly verify damage claims using satellite data and Gemma 4.
        </p>
        <Link 
          to="/login"
          className="inline-flex items-center justify-center px-8 py-4 text-base font-medium text-white bg-green-600 hover:bg-green-700 rounded-lg shadow transition-colors"
        >
          Log In to Dashboard
        </Link>
      </div>
    </div>
  );
}
