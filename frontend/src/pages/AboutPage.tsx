import React from 'react';
import { ShieldAlert, Database, Cpu, Globe } from 'lucide-react';
import { useI18n } from '../hooks/useI18n';

export const AboutPage: React.FC = () => {
  const { t } = useI18n();

  return (
    <div className="max-w-4xl mx-auto space-y-6 py-4 px-4">
      <div>
        <h1 className="text-2xl font-bold text-[#14532D]">{t('about.title')}</h1>
        <p className="text-sm text-gray-600 mt-1">{t('about.subtitle')}</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <div className="bg-white border border-gray-200 rounded-2xl p-6 space-y-2">
          <div className="flex items-center gap-2 text-[#15803D] font-semibold">
            <Cpu className="h-5 w-5" />
            <h2>AI &amp; ML Modules</h2>
          </div>
          <p className="text-sm text-gray-700 leading-relaxed">
            <strong>Leaf Disease Detection:</strong> Baseline CNN compared against MobileNetV2
            transfer learning with Grad-CAM region attribution, image quality verification, and
            uncertainty thresholding.
          </p>
          <p className="text-sm text-gray-700 leading-relaxed">
            <strong>Soil NLP Analyzer:</strong> PyMuPDF text extraction, Tesseract OCR for scanned
            reports, and spaCy + regex entity normalization mapped to ICAR Soil Health Card critical
            limits.
          </p>
          <p className="text-sm text-gray-700 leading-relaxed">
            <strong>Yield Prediction:</strong> scikit-learn regression pipelines (Linear Regression,
            Random Forest, Gradient Boosting) trained with chronological splits to prevent data
            leakage.
          </p>
        </div>

        <div className="bg-white border border-gray-200 rounded-2xl p-6 space-y-2">
          <div className="flex items-center gap-2 text-[#92400E] font-semibold">
            <Database className="h-5 w-5" />
            <h2>Verified Datasets &amp; Weather</h2>
          </div>
          <p className="text-sm text-gray-700 leading-relaxed">
            Leaf classification uses the public-domain <strong>PlantVillage</strong> dataset (CC0
            1.0). Yield forecasting uses historical Indian agricultural statistics across states,
            seasons, rainfall, and cultivated area.
          </p>
          <p className="text-sm text-gray-700 leading-relaxed">
            Live weather forecasts are fetched directly from <strong>Open-Meteo</strong> without
            fabricated fallback data when offline.
          </p>
        </div>

        <div className="bg-white border border-gray-200 rounded-2xl p-6 space-y-2">
          <div className="flex items-center gap-2 text-[#14532D] font-semibold">
            <ShieldAlert className="h-5 w-5" />
            <h2>Responsible Agricultural Guidance</h2>
          </div>
          <p className="text-sm text-gray-700 leading-relaxed">
            AgriSense AI provides decision-support insights, never definitive agronomic diagnoses or
            unverified chemical prescriptions. Uncertain images or low-confidence OCR extractions are
            explicitly flagged for farmer review and specialist consultation.
          </p>
        </div>

        <div className="bg-white border border-gray-200 rounded-2xl p-6 space-y-2">
          <div className="flex items-center gap-2 text-[#15803D] font-semibold">
            <Globe className="h-5 w-5" />
            <h2>Farmer-First Bilingual PWA</h2>
          </div>
          <p className="text-sm text-gray-700 leading-relaxed">
            Designed for mobile and desktop use in English and Telugu (తెలుగు), supporting mobile
            camera capture, installable PWA mode, and offline viewing of cached farm records.
          </p>
        </div>
      </div>
    </div>
  );
};
