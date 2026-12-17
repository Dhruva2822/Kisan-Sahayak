import React, { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, FileText, FlaskConical, Upload } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, getErrorMessage } from '../services/api';
import { useI18n } from '../hooks/useI18n';
import type { Farm } from './FarmsPage';

interface SoilParameterItem {
  id?: number;
  parameter_name: string;
  raw_value?: string | null;
  normalized_value?: number | null;
  unit?: string | null;
  status: 'low' | 'optimal' | 'high' | 'missing';
  reference_min?: number | null;
  reference_max?: number | null;
  uncertain_ocr_flag: boolean;
  farmer_verified: boolean;
}

interface SoilReportResponse {
  id: number;
  farm_id?: number | null;
  source_type: string;
  soil_type?: string | null;
  overall_health_status: string;
  ocr_confidence?: number | null;
  needs_manual_review: boolean;
  parameters: SoilParameterItem[];
  summary: {
    suitable_crops?: string[];
    recommendations?: string[];
  };
}

const PARAM_NAMES = [
  'pH',
  'Nitrogen',
  'Phosphorus',
  'Potassium',
  'Organic Carbon',
  'Electrical Conductivity',
  'Soil Moisture',
  'Sulphur',
  'Zinc',
  'Iron',
  'Boron',
];

export const SoilAnalyzerPage: React.FC = () => {
  const { t } = useI18n();
  const [tab, setTab] = useState<'upload' | 'text' | 'manual'>('upload');
  const [farms, setFarms] = useState<Farm[]>([]);
  const [farmId, setFarmId] = useState('');
  const [soilType, setSoilType] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [rawText, setRawText] = useState('');
  const [manualValues, setManualValues] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);
  const [savingReview, setSavingReview] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [report, setReport] = useState<SoilReportResponse | null>(null);
  const [editedParams, setEditedParams] = useState<Record<string, string>>({});

  useEffect(() => {
    api
      .get<Farm[]>('/farms')
      .then((r) => setFarms(r.data))
      .catch(() => {});
  }, []);

  const populateEditable = (rep: SoilReportResponse) => {
    const map: Record<string, string> = {};
    for (const p of rep.parameters) {
      map[p.parameter_name] =
        p.normalized_value !== null && p.normalized_value !== undefined
          ? String(p.normalized_value)
          : '';
    }
    setEditedParams(map);
    setSoilType(rep.soil_type || '');
  };

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setSuccessMsg('');
    try {
      let res;
      if (tab === 'upload') {
        if (!file) {
          setError('Please choose a PDF or image soil report file.');
          setLoading(false);
          return;
        }
        const fd = new FormData();
        fd.append('file', file);
        if (farmId) fd.append('farm_id', farmId);
        if (soilType) fd.append('soil_type', soilType);
        res = await api.post<SoilReportResponse>('/soil/analyze', fd, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
      } else if (tab === 'text') {
        res = await api.post<SoilReportResponse>('/soil/analyze-json', {
          farm_id: farmId ? Number(farmId) : null,
          soil_type: soilType || null,
          raw_text: rawText,
        });
      } else {
        const numericPayload: Record<string, number | null> = {};
        for (const name of PARAM_NAMES) {
          const val = manualValues[name];
          numericPayload[name] = val !== undefined && val.trim() !== '' ? Number(val) : null;
        }
        res = await api.post<SoilReportResponse>('/soil/analyze-json', {
          farm_id: farmId ? Number(farmId) : null,
          soil_type: soilType || null,
          parameters: numericPayload,
        });
      }
      setReport(res.data);
      populateEditable(res.data);
    } catch (err) {
      setReport(null);
      setError(getErrorMessage(err, 'Please upload valid soil report only'));
    } finally {
      setLoading(false);
    }
  };

  const handleSaveVerification = async () => {
    if (!report) return;
    setSavingReview(true);
    setError('');
    setSuccessMsg('');
    try {
      const payload = {
        soil_type: soilType || null,
        parameters: report.parameters.map((p) => {
          const rawStr = editedParams[p.parameter_name];
          const num = rawStr !== undefined && rawStr.trim() !== '' ? Number(rawStr) : null;
          return {
            parameter_name: p.parameter_name,
            normalized_value: Number.isFinite(num) ? num : null,
            farmer_verified: true,
          };
        }),
      };
      const res = await api.put<SoilReportResponse>(`/soil/${report.id}/verify`, payload);
      setReport(res.data);
      populateEditable(res.data);
      setSuccessMsg('Verified soil parameters saved.');
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSavingReview(false);
    }
  };

  const chartData =
    report?.parameters
      .filter((p) => p.normalized_value !== null && p.normalized_value !== undefined)
      .map((p) => ({
        name: p.parameter_name
          .replace('Electrical Conductivity', 'EC')
          .replace('Organic Carbon', 'OC'),
        value: p.normalized_value,
      })) || [];

  const statusBadge = (status: string) => {
    if (status === 'optimal') return 'bg-[#EBF2EA] text-[#1E3B23]';
    if (status === 'low') return 'bg-amber-100 text-[#8B5228]';
    if (status === 'high') return 'bg-orange-100 text-orange-900';
    return 'bg-gray-100 text-gray-600';
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#1E3B23]">{t('soil.title')}</h1>
        <p className="text-sm text-gray-600 mt-1">{t('soil.subtitle')}</p>
      </div>

      <div className="bg-white border border-[#E2E0D6] rounded-2xl p-5 md:p-6 space-y-5">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setTab('upload')}
            className={`px-4 py-2.5 rounded-xl text-sm font-semibold min-h-[44px] flex items-center gap-2 ${
              tab === 'upload'
                ? 'bg-[#2D5A34] text-white'
                : 'bg-[#FAF8F2] text-gray-700 border border-[#D6D3C7]'
            }`}
          >
            <Upload className="h-4 w-4" />
            <span>{t('soil.tabUpload')}</span>
          </button>
          <button
            type="button"
            onClick={() => setTab('text')}
            className={`px-4 py-2.5 rounded-xl text-sm font-semibold min-h-[44px] flex items-center gap-2 ${
              tab === 'text'
                ? 'bg-[#2D5A34] text-white'
                : 'bg-[#FAF8F2] text-gray-700 border border-[#D6D3C7]'
            }`}
          >
            <FileText className="h-4 w-4" />
            <span>{t('soil.tabText')}</span>
          </button>
          <button
            type="button"
            onClick={() => setTab('manual')}
            className={`px-4 py-2.5 rounded-xl text-sm font-semibold min-h-[44px] flex items-center gap-2 ${
              tab === 'manual'
                ? 'bg-[#2D5A34] text-white'
                : 'bg-[#FAF8F2] text-gray-700 border border-[#D6D3C7]'
            }`}
          >
            <FlaskConical className="h-4 w-4" />
            <span>{t('soil.tabManual')}</span>
          </button>
        </div>

        <form onSubmit={handleAnalyze} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">{t('common.selectFarm')}</label>
              <select
                value={farmId}
                onChange={(e) => setFarmId(e.target.value)}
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
            <div>
              <label className="block text-sm font-medium mb-1">{t('farms.soilType')}</label>
              <input
                type="text"
                placeholder="e.g. Red Loamy, Black Cotton (optional)"
                value={soilType}
                onChange={(e) => setSoilType(e.target.value)}
                className="w-full rounded-xl border border-[#D6D3C7] px-3.5 py-2.5 min-h-[46px]"
              />
            </div>
          </div>

          {tab === 'upload' && (
            <div className="border-2 border-dashed border-[#D6D3C7] rounded-2xl p-6 text-center bg-[#FAF8F2]">
              <input
                type="file"
                accept=".pdf,.jpg,.jpeg,.png"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                className="mx-auto block text-sm text-gray-700"
              />
              <p className="text-xs text-gray-500 mt-2">
                Supports digital PDFs and scanned Soil Health Cards (PDF/JPG/PNG, max 10 MB).
              </p>
            </div>
          )}

          {tab === 'text' && (
            <textarea
              rows={6}
              required
              placeholder="Paste soil report text, e.g.: Soil Type: Red Loamy, pH: 6.4, EC: 0.42 dS/m, Nitrogen: 210 kg/ha, Phosphorus: 16 kg/ha, Potassium: 190 kg/ha"
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              className="w-full rounded-xl border border-[#D6D3C7] p-3.5 text-sm focus:ring-2 focus:ring-[#2D5A34]"
            />
          )}

          {tab === 'manual' && (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
              {PARAM_NAMES.map((name) => (
                <div key={name}>
                  <label className="block text-xs font-medium text-gray-700 mb-1">{name}</label>
                  <input
                    type="number"
                    step="any"
                    placeholder="Leave blank if unavailable"
                    value={manualValues[name] || ''}
                    onChange={(e) =>
                      setManualValues({ ...manualValues, [name]: e.target.value })
                    }
                    className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2 text-sm min-h-[42px]"
                  />
                </div>
              ))}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="px-6 py-3 rounded-xl bg-[#2D5A34] hover:bg-[#1E3B23] text-white font-semibold min-h-[48px] disabled:opacity-60"
          >
            {loading ? t('common.loading') : t('soil.analyzeBtn')}
          </button>
        </form>

        {error && (
          <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
            {error}
          </div>
        )}
        {successMsg && (
          <div className="p-3.5 rounded-xl bg-[#EBF2EA] text-[#1E3B23] text-sm font-medium">
            {successMsg}
          </div>
        )}
      </div>

      {report && (
        <div className="space-y-6">
          <div className="bg-white border border-[#E2E0D6] rounded-2xl p-6 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h2 className="text-xl font-bold text-[#1E3B23]">
                  {report.overall_health_status}
                </h2>
                <p className="text-sm text-gray-600">
                  Soil Type: <strong>{report.soil_type || 'Unspecified'}</strong>
                </p>
              </div>
              {report.needs_manual_review ? (
                <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-amber-100 text-[#8B5228] text-xs font-semibold">
                  <AlertCircle className="h-4 w-4" />
                  Needs Manual Verification
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-[#EBF2EA] text-[#1E3B23] text-xs font-semibold">
                  <CheckCircle2 className="h-4 w-4" />
                  Validated
                </span>
              )}
            </div>

            <p className="text-xs text-gray-600">{t('soil.reviewNotice')}</p>

            <div className="overflow-x-auto">
              <table className="w-full text-sm border-collapse">
                <thead>
                  <tr className="border-b border-[#E2E0D6] text-left text-gray-600">
                    <th className="py-2 pr-3">{t('soil.parameter')}</th>
                    <th className="py-2 pr-3">{t('soil.value')}</th>
                    <th className="py-2 pr-3">{t('soil.unit')}</th>
                    <th className="py-2 pr-3">{t('soil.range')}</th>
                    <th className="py-2">{t('soil.status')}</th>
                  </tr>
                </thead>
                <tbody>
                  {report.parameters.map((p) => (
                    <tr key={p.parameter_name} className="border-b border-[#FAF8F2]">
                      <td className="py-2.5 pr-3 font-medium">{p.parameter_name}</td>
                      <td className="py-2.5 pr-3">
                        <input
                          type="number"
                          step="any"
                          placeholder="Missing"
                          value={editedParams[p.parameter_name] ?? ''}
                          onChange={(e) =>
                            setEditedParams({
                              ...editedParams,
                              [p.parameter_name]: e.target.value,
                            })
                          }
                          className="w-28 rounded-lg border border-[#D6D3C7] px-2.5 py-1.5 text-sm"
                        />
                      </td>
                      <td className="py-2.5 pr-3 text-gray-600">{p.unit || '—'}</td>
                      <td className="py-2.5 pr-3 text-gray-600">
                        {p.reference_min != null && p.reference_max != null
                          ? `${p.reference_min} – ${p.reference_max}`
                          : '—'}
                      </td>
                      <td className="py-2.5">
                        <span
                          className={`px-2.5 py-1 rounded-full text-xs font-semibold capitalize ${statusBadge(
                            p.status
                          )}`}
                        >
                          {p.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <button
              type="button"
              disabled={savingReview}
              onClick={() => void handleSaveVerification()}
              className="px-5 py-2.5 rounded-xl bg-[#1E3B23] text-white font-semibold text-sm min-h-[44px] disabled:opacity-60"
            >
              {savingReview ? t('common.loading') : t('soil.verifyBtn')}
            </button>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {chartData.length > 0 && (
              <div className="bg-white border border-[#E2E0D6] rounded-2xl p-6">
                <h3 className="font-bold text-[#1E3B23] mb-4">Extracted Nutrient Profile</h3>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E0D6" />
                      <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="value" fill="#2D5A34" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            <div className="bg-white border border-[#E2E0D6] rounded-2xl p-6 space-y-4">
              <div>
                <h3 className="font-bold text-[#1E3B23] mb-2">{t('soil.cropSuitability')}</h3>
                <div className="flex flex-wrap gap-2">
                  {(report.summary.suitable_crops || []).map((c) => (
                    <span
                      key={c}
                      className="px-3 py-1 rounded-full bg-[#EBF2EA] text-[#1E3B23] text-xs font-semibold"
                    >
                      {c}
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <h3 className="font-bold text-[#1E3B23] mb-2">{t('soil.recommendations')}</h3>
                <ul className="text-sm text-gray-700 space-y-2 list-disc pl-4">
                  {(report.summary.recommendations || []).map((rec) => (
                    <li key={rec}>{rec}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
