import React, { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  Camera,
  CheckCircle2,
  Leaf,
  ShieldAlert,
  Upload,
  WifiOff,
} from 'lucide-react';
import { api, getErrorMessage } from '../services/api';
import { useI18n } from '../hooks/useI18n';
import { useOnlineStatus } from '../hooks/useOnlineStatus';
import type { Farm } from './FarmsPage';

interface DiseaseResult {
  id: number;
  farm_id?: number | null;
  image_url: string;
  gradcam_url?: string | null;
  image_quality_score: number;
  is_inconclusive: boolean;
  inconclusive_reason?: string | null;
  identified_crop?: string | null;
  predicted_disease?: string | null;
  health_status: string;
  confidence_score?: number | null;
  model_version: string;
  details: {
    description?: string;
    symptoms?: string[];
    preventive_measures?: string[];
    next_steps?: string[];
  };
  created_at: string;
}

export const DiseaseDetectionPage: React.FC = () => {
  const { t } = useI18n();
  const isOnline = useOnlineStatus();

  const [farms, setFarms] = useState<Farm[]>([]);
  const [selectedFarmId, setSelectedFarmId] = useState<string>('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<DiseaseResult | null>(null);
  const [cameraOpen, setCameraOpen] = useState(false);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  useEffect(() => {
    api
      .get<Farm[]>('/farms')
      .then((res) => setFarms(res.data))
      .catch(() => {});
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((tr) => tr.stop());
      }
    };
  }, []);

  const handleFileChange = (file: File | null) => {
    if (!file) return;
    setSelectedFile(file);
    setResult(null);
    setError('');
    setPreviewUrl(URL.createObjectURL(file));
  };

  const runAnalysis = async () => {
    if (!selectedFile) return;
    setAnalyzing(true);
    setError('');
    setResult(null);
    try {
      const formData = new FormData();
      formData.append('file', selectedFile);
      if (selectedFarmId) {
        formData.append('farm_id', selectedFarmId);
      }
      const res = await api.post<DiseaseResult>('/disease/predict', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setResult(res.data);
    } catch (err) {
      setError(getErrorMessage(err, 'Please upload a Valid image only'));
    } finally {
      setAnalyzing(false);
    }
  };

  const startLiveCamera = async () => {
    setError('');
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('Live camera is not supported on this browser. Use Upload Leaf Photo.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' } },
      });
      streamRef.current = stream;
      setCameraOpen(true);
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
        }
      }, 80);
    } catch {
      setError('Camera permission denied or unavailable.');
    }
  };

  const stopLiveCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((tr) => tr.stop());
      streamRef.current = null;
    }
    setCameraOpen(false);
  };

  const capturePhoto = () => {
    const video = videoRef.current;
    if (!video) return;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (blob) {
          const captured = new File([blob], `leaf_capture_${Date.now()}.jpg`, {
            type: 'image/jpeg',
          });
          handleFileChange(captured);
          stopLiveCamera();
        }
      },
      'image/jpeg',
      0.92
    );
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#1E3B23]">{t('disease.title')}</h1>
        <p className="text-sm text-gray-600 mt-1">{t('disease.subtitle')}</p>
      </div>

      {!isOnline && (
        <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-sm text-[#8B5228] flex items-center gap-2">
          <WifiOff className="h-4 w-4 shrink-0" />
          <span>{t('common.onlineRequired')}</span>
        </div>
      )}

      <div className="bg-white border border-[#E2E0D6] rounded-2xl p-5 md:p-6 space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-end">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              {t('common.selectFarm')}
            </label>
            <select
              value={selectedFarmId}
              onChange={(e) => setSelectedFarmId(e.target.value)}
              className="w-full rounded-xl border border-[#D6D3C7] px-3.5 py-2.5 bg-white min-h-[46px]"
            >
              <option value="">{t('common.allFarms')} (Optional)</option>
              {farms.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.name} ({f.district})
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-col sm:flex-row gap-3">
            <label className="flex-1 cursor-pointer inline-flex items-center justify-center gap-2 px-4 py-3 rounded-xl bg-[#EBF2EA] hover:bg-[#DCE7DA] text-[#1E3B23] font-semibold min-h-[48px]">
              <Upload className="h-5 w-5" />
              <span>{t('disease.uploadLabel')}</span>
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="hidden"
                onChange={(e) => handleFileChange(e.target.files?.[0] || null)}
              />
            </label>

            <label className="sm:hidden flex-1 cursor-pointer inline-flex items-center justify-center gap-2 px-4 py-3 rounded-xl border border-[#2D5A34] text-[#2D5A34] font-semibold min-h-[48px]">
              <Camera className="h-5 w-5" />
              <span>{t('disease.cameraLabel')}</span>
              <input
                type="file"
                accept="image/*"
                capture="environment"
                className="hidden"
                onChange={(e) => handleFileChange(e.target.files?.[0] || null)}
              />
            </label>

            <button
              type="button"
              onClick={cameraOpen ? stopLiveCamera : () => void startLiveCamera()}
              className="hidden sm:inline-flex flex-1 items-center justify-center gap-2 px-4 py-3 rounded-xl border border-[#2D5A34] text-[#2D5A34] hover:bg-[#EBF2EA] font-semibold min-h-[48px]"
            >
              <Camera className="h-5 w-5" />
              <span>{cameraOpen ? t('common.cancel') : t('disease.cameraLabel')}</span>
            </button>
          </div>
        </div>

        {cameraOpen && (
          <div className="rounded-2xl border border-[#E2E0D6] p-4 bg-[#FAF8F2] space-y-3">
            <video
              ref={videoRef}
              autoPlay
              playsInline
              className="w-full max-h-80 rounded-xl bg-black object-contain mx-auto"
            />
            <div className="flex justify-center gap-3">
              <button
                type="button"
                onClick={capturePhoto}
                className="px-6 py-3 rounded-xl bg-[#2D5A34] text-white font-semibold min-h-[48px]"
              >
                Capture Photo
              </button>
              <button
                type="button"
                onClick={stopLiveCamera}
                className="px-5 py-3 rounded-xl border border-[#D6D3C7] bg-white font-medium"
              >
                {t('common.cancel')}
              </button>
            </div>
          </div>
        )}

        {previewUrl && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-center pt-2">
            <img
              src={previewUrl}
              alt="Selected leaf preview"
              className="w-full max-h-72 object-contain rounded-xl border border-[#E2E0D6] bg-[#FAF8F2]"
            />

            <div className="space-y-4">
              <p className="text-sm text-gray-700">
                Only clear crop leaf or plant photos are accepted. Unrelated images are rejected.
              </p>
              <button
                type="button"
                disabled={analyzing || !isOnline}
                onClick={() => void runAnalysis()}
                className="w-full py-3.5 rounded-xl bg-[#2D5A34] hover:bg-[#1E3B23] text-white font-semibold text-base min-h-[50px] disabled:opacity-60 flex items-center justify-center gap-2"
              >
                <Leaf className="h-5 w-5" />
                <span>{analyzing ? t('common.loading') : t('disease.analyzeBtn')}</span>
              </button>
            </div>
          </div>
        )}

        {error && (
          <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-sm font-medium text-red-700">
            {error}
          </div>
        )}
      </div>

      {result && (
        <div className="bg-white border border-[#E2E0D6] rounded-2xl p-6 space-y-6">
          {result.is_inconclusive ? (
            <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 flex items-start gap-3">
              <AlertTriangle className="h-6 w-6 text-[#8B5228] shrink-0 mt-0.5" />
              <div>
                <h2 className="text-lg font-bold text-[#8B5228]">
                  {t('disease.inconclusiveTitle')}
                </h2>
                <p className="text-sm text-gray-700 mt-1">{result.inconclusive_reason}</p>
              </div>
            </div>
          ) : (
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-[#E2E0D6] pb-4">
              <div className="flex items-start gap-3">
                {result.health_status === 'healthy' ? (
                  <CheckCircle2 className="h-8 w-8 text-[#2D5A34] shrink-0" />
                ) : (
                  <ShieldAlert className="h-8 w-8 text-[#8B5228] shrink-0" />
                )}
                <div>
                  <div className="text-sm font-medium text-gray-500">
                    {t('disease.crop')}:{' '}
                    <strong className="text-[#262924]">{result.identified_crop}</strong>
                  </div>
                  <h2 className="text-2xl font-bold text-[#1E3B23]">{result.predicted_disease}</h2>
                </div>
              </div>

              <div className="flex flex-wrap gap-2">
                <span
                  className={`px-3 py-1.5 rounded-full text-sm font-semibold ${
                    result.health_status === 'healthy'
                      ? 'bg-[#EBF2EA] text-[#1E3B23]'
                      : 'bg-amber-100 text-[#8B5228]'
                  }`}
                >
                  {result.health_status === 'healthy' ? 'Healthy' : 'Potentially Diseased'}
                </span>
                {result.confidence_score != null && (
                  <span className="px-3 py-1.5 rounded-full bg-[#FAF8F2] border border-[#E2E0D6] text-gray-800 text-sm font-semibold">
                    {t('disease.confidence')}: {(result.confidence_score * 100).toFixed(1)}%
                  </span>
                )}
              </div>
            </div>
          )}

          {result.gradcam_url && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <div className="text-xs font-semibold text-gray-500 mb-1.5">Original Leaf</div>
                <img
                  src={result.image_url}
                  alt="Uploaded leaf"
                  className="w-full max-h-64 object-contain rounded-xl border border-[#E2E0D6] bg-[#FAF8F2]"
                />
              </div>
              <div>
                <div className="text-xs font-semibold text-[#1E3B23] mb-1.5">
                  {t('disease.gradcamTitle')}
                </div>
                <img
                  src={result.gradcam_url}
                  alt="Grad-CAM heatmap overlay"
                  className="w-full max-h-64 object-contain rounded-xl border border-[#E2E0D6] bg-[#FAF8F2]"
                />
              </div>
            </div>
          )}

          {result.details.description && (
            <p className="text-sm text-gray-700 leading-relaxed">{result.details.description}</p>
          )}

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {result.details.symptoms && result.details.symptoms.length > 0 && (
              <div className="p-4 rounded-xl bg-[#FAF8F2] border border-[#E2E0D6]">
                <h3 className="font-semibold text-[#1E3B23] mb-2">{t('disease.symptoms')}</h3>
                <ul className="text-sm text-gray-700 space-y-1.5 list-disc pl-4">
                  {result.details.symptoms.map((s) => (
                    <li key={s}>{s}</li>
                  ))}
                </ul>
              </div>
            )}

            {result.details.preventive_measures && result.details.preventive_measures.length > 0 && (
              <div className="p-4 rounded-xl bg-[#FAF8F2] border border-[#E2E0D6]">
                <h3 className="font-semibold text-[#1E3B23] mb-2">{t('disease.preventive')}</h3>
                <ul className="text-sm text-gray-700 space-y-1.5 list-disc pl-4">
                  {result.details.preventive_measures.map((m) => (
                    <li key={m}>{m}</li>
                  ))}
                </ul>
              </div>
            )}

            {result.details.next_steps && result.details.next_steps.length > 0 && (
              <div className="p-4 rounded-xl bg-[#EBF2EA] border border-[#2D5A34]/20">
                <h3 className="font-semibold text-[#1E3B23] mb-2">{t('disease.nextSteps')}</h3>
                <ul className="text-sm text-gray-700 space-y-1.5 list-disc pl-4">
                  {result.details.next_steps.map((n) => (
                    <li key={n}>{n}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          <div className="text-xs text-gray-500 border-t border-[#E2E0D6] pt-3">
            {t('disease.disclaimer')} {t('common.consultSpecialist')}
          </div>
        </div>
      )}
    </div>
  );
};
