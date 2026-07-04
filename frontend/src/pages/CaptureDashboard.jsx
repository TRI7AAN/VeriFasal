import { useState } from 'react';
import ClaimCaptureForm from '../components/ClaimCaptureForm';
import VerdictCard from '../components/VerdictCard';

export default function CaptureDashboard() {
  const [verdict, setVerdict] = useState(null);

  return (
    <div className="flex-1 overflow-y-auto p-4 md:p-6 pb-20">
      <ClaimCaptureForm onVerdict={setVerdict} />
      
      {verdict && (
        <div className="max-w-2xl mx-auto">
          <VerdictCard verdict={verdict} />
        </div>
      )}
    </div>
  );
}
