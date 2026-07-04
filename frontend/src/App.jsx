import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import CaptureDashboard from './pages/CaptureDashboard';
import ReviewerDashboard from './pages/ReviewerDashboard';

function DashboardRouter() {
  const { user } = useAuth();
  
  if (!user) return null; // Handled by ProtectedRoute

  if (user.role === 'farmer') {
    return <CaptureDashboard />;
  } else if (user.role === 'reviewer') {
    return <ReviewerDashboard />;
  }

  // Fallback if role is unknown
  return <Navigate to="/" replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route 
            path="/app" 
            element={
              <ProtectedRoute>
                <DashboardRouter />
              </ProtectedRoute>
            } 
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
