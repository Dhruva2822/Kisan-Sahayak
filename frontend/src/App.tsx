import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './hooks/useAuth';
import { I18nProvider } from './hooks/useI18n';
import { ProtectedRoute } from './components/ProtectedRoute';
import { GlobalLeafFeedback } from './components/GlobalLeafFeedback';
import { AppLayout } from './layouts/AppLayout';
import { LandingPage } from './pages/LandingPage';
import { RegisterPage } from './pages/RegisterPage';
import { LoginPage } from './pages/LoginPage';
import { FarmsPage } from './pages/FarmsPage';
import { ProfilePage } from './pages/ProfilePage';
import { HelpFeedbackPage } from './pages/HelpFeedbackPage';
import { DashboardPage } from './pages/DashboardPage';
import { DiseaseDetectionPage } from './pages/DiseaseDetectionPage';
import { SoilAnalyzerPage } from './pages/SoilAnalyzerPage';
import { YieldPredictionPage } from './pages/YieldPredictionPage';
import { WeatherPage } from './pages/WeatherPage';
import { HistoryPage } from './pages/HistoryPage';

const withLayout = (node: React.ReactNode) => (
  <ProtectedRoute>
    <AppLayout>{node}</AppLayout>
  </ProtectedRoute>
);

export function App() {
  return (
    <I18nProvider>
      <AuthProvider>
        <GlobalLeafFeedback />
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/login" element={<LoginPage />} />

            <Route path="/dashboard" element={withLayout(<DashboardPage />)} />
            <Route path="/analytics" element={<Navigate to="/dashboard?tab=trends" replace />} />
            <Route path="/disease-detection" element={withLayout(<DiseaseDetectionPage />)} />
            <Route path="/soil-analyzer" element={withLayout(<SoilAnalyzerPage />)} />
            <Route path="/yield-prediction" element={withLayout(<YieldPredictionPage />)} />
            <Route path="/farms" element={withLayout(<FarmsPage />)} />
            <Route path="/weather" element={withLayout(<WeatherPage />)} />
            <Route path="/history" element={withLayout(<HistoryPage />)} />
            <Route path="/profile" element={withLayout(<ProfilePage />)} />
            <Route path="/help" element={withLayout(<HelpFeedbackPage />)} />
            <Route path="/about" element={<Navigate to="/help" replace />} />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </I18nProvider>
  );
}

export default App;
