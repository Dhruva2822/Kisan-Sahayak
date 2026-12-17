import React, { useEffect, useState } from 'react';
import { CheckSquare, TrendingUp } from 'lucide-react';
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

interface YieldMeta {
  available: boolean;
  model_name?: string;
  model_version?: string;
  supported_crops: string[];
  supported_states: string[];
  supported_seasons: string[];
}

interface YieldResult {
  id: number;
  crop_name: string;
  state: string;
  season: string;
  area_hectares: number;
  rainfall_mm: number;
  predicted_yield_t_ha: number;
  predicted_production_tonnes: number;
  uncertainty_low_t_ha?: number | null;
  uncertainty_high_t_ha?: number | null;
  historical_dataset_avg_t_ha?: number | null;
  model_name: string;
  model_version: string;
  feature_importances: { feature: string; importance: number }[];
  insights: string[];
}

interface ScenarioItem {
  label: string;
  rainfall_mm: number;
  predicted_yield_t_ha: number;
  predicted_production_tonnes: number;
}

export const YieldPredictionPage: React.FC = () => {
  const { t } = useI18n();
  const [meta, setMeta] = useState<YieldMeta | null>(null);
  const [farms, setFarms] = useState<Farm[]>([]);

  const [form, setForm] = useState({
    farm_id: '',
    crop_name: 'Rice',
    state: 'Andhra Pradesh',
    district: '',
    season: 'Kharif',
    soil_type: 'Red Loamy',
    area_hectares: 2.0,
    rainfall_mm: 950,
  });

  const [actualForm, setActualForm] = useState({
    farm_id: '',
    crop_name: 'Rice',
    season: 'Kharif',
    crop_year: new Date().getFullYear(),
    area_hectares: 2.0,
    actual_production_tonnes: 6.5,
    notes: '',
  });

  const [loading, setLoading] = useState(false);
  const [savingActual, setSavingActual] = useState(false);
  const [error, setError] = useState('');
  const [actualMsg, setActualMsg] = useState('');
  const [result, setResult] = useState<YieldResult | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioItem[]>([]);

  useEffect(() => {
    api
      .get<YieldMeta>('/yield/metadata')
      .then((res) => {
        setMeta(res.data);
        if (res.data.supported_crops.length > 0 && !res.data.supported_crops.includes(form.crop_name)) {
          setForm((f) => ({ ...f, crop_name: res.data.supported_crops[0] }));
        }
      })
      .catch(() => {});

    api
      .get<Farm[]>('/farms')
      .then((res) => setFarms(res.data))
      .catch(() => {});
  }, []);

  const handlePredict = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const payload = {
        ...form,
        farm_id: form.farm_id ? Number(form.farm_id) : null,
      };
      const [predRes, simRes] = await Promise.all([
        api.post<YieldResult>('/yield/predict', payload),
        api.post<{ scenarios: ScenarioItem[] }>('/yield/simulate', payload),
      ]);
      setResult(predRes.data);
      setScenarios(simRes.data.scenarios || []);
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to compute yield prediction.'));
    } finally {
      setLoading(false);
    }
  };

  const handleSaveActual = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingActual(true);
    setActualMsg('');
    setError('');
    try {
      await api.post('/yield/actual', {
        ...actualForm,
        farm_id: actualForm.farm_id ? Number(actualForm.farm_id) : null,
      });
      setActualMsg('Actual harvest yield recorded successfully.');
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSavingActual(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#14532D]">{t('yield.title')}</h1>
        <p className="text-sm text-gray-600 mt-1">{t('yield.subtitle')}</p>
      </div>

      {meta && !meta.available && (
        <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-sm text-[#92400E]">
          Yield prediction model is currently unavailable. Train the model using{' '}
          <code>ml/yield_prediction/train_yield_model.py</code>.
        </div>
      )}

      {error && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form
          onSubmit={handlePredict}
          className="lg:col-span-2 bg-white border border-gray-200 rounded-2xl p-6 space-y-4 shadow-sm"
        >
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">{t('common.selectFarm')}</label>
              <select
                value={form.farm_id}
                onChange={(e) => {
                  const id = e.target.value;
                  const f = farms.find((x) => String(x.id) === id);
                  setForm({
                    ...form,
                    farm_id: id,
                    state:
                      f?.state && meta?.supported_states.includes(f.state)
                        ? f.state
                        : form.state,
                    district: f?.district || form.district,
                    area_hectares: f?.area_hectares || form.area_hectares,
                  });
                }}
                className="w-full rounded-xl border border-gray-300 px-3 py-2.5 bg-white min-h-[46px]"
              >
                <option value="">Custom / Unlinked</option>
                {farms.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name} ({f.area_hectares} ha)
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">Crop</label>
              {meta?.supported_crops?.length ? (
                <select
                  value={form.crop_name}
                  onChange={(e) => setForm({ ...form, crop_name: e.target.value })}
                  className="w-full rounded-xl border border-gray-300 px-3 py-2.5 bg-white min-h-[46px]"
                >
                  {meta.supported_crops.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="text"
                  required
                  value={form.crop_name}
                  onChange={(e) => setForm({ ...form, crop_name: e.target.value })}
                  className="w-full rounded-xl border border-gray-300 px-3 py-2.5 min-h-[46px]"
                />
              )}
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">{t('auth.state')}</label>
              {meta?.supported_states?.length ? (
                <select
                  value={form.state}
                  onChange={(e) => setForm({ ...form, state: e.target.value })}
                  className="w-full rounded-xl border border-gray-300 px-3 py-2.5 bg-white min-h-[46px]"
                >
                  {meta.supported_states.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="text"
                  required
                  value={form.state}
                  onChange={(e) => setForm({ ...form, state: e.target.value })}
                  className="w-full rounded-xl border border-gray-300 px-3 py-2.5 min-h-[46px]"
                />
              )}
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">{t('farms.season')}</label>
              <select
                value={form.season}
                onChange={(e) => setForm({ ...form, season: e.target.value })}
                className="w-full rounded-xl border border-gray-300 px-3 py-2.5 bg-white min-h-[46px]"
              >
                {(meta?.supported_seasons?.length
                  ? meta.supported_seasons
                  : ['Kharif', 'Rabi', 'Summer', 'Whole Year']
                ).map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">{t('farms.area')}</label>
              <input
                type="number"
                step="0.01"
                min="0.05"
                required
                value={form.area_hectares}
                onChange={(e) => setForm({ ...form, area_hectares: Number(e.target.value) })}
                className="w-full rounded-xl border border-gray-300 px-3 py-2.5 min-h-[46px]"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-sm font-medium">Annual Rainfall (mm)</label>
                <span className="text-xs font-bold text-[#15803D]">{form.rainfall_mm} mm</span>
              </div>
              <input
                type="range"
                min={200}
                max={2500}
                step={25}
                value={form.rainfall_mm}
                onChange={(e) => setForm({ ...form, rainfall_mm: Number(e.target.value) })}
                className="w-full accent-[#15803D]"
              />
              <div className="flex gap-2 mt-1.5">
                {[
                  { label: 'Dry (550)', val: 550 },
                  { label: 'Normal (950)', val: 950 },
                  { label: 'Monsoon (1450)', val: 1450 },
                ].map((p) => (
                  <button
                    key={p.val}
                    type="button"
                    onClick={() => setForm({ ...form, rainfall_mm: p.val })}
                    className="px-2.5 py-1 rounded-lg bg-[#F8FAF5] border border-gray-200 text-xs font-medium hover:bg-[#DCFCE7]"
                  >
                    {p.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl bg-[#2D5A34] hover:bg-[#1E3B23] text-white font-semibold min-h-[48px] disabled:opacity-60"
          >
            <TrendingUp className="h-5 w-5" />
            <span>{loading ? t('common.loading') : t('yield.predictBtn')}</span>
          </button>
        </form>

        <form
          onSubmit={handleSaveActual}
          className="bg-white border border-gray-200 rounded-2xl p-6 space-y-3 shadow-sm"
        >
          <div className="flex items-center gap-2 text-[#92400E] font-bold">
            <CheckSquare className="h-5 w-5" />
            <h2>{t('yield.recordActualTitle')}</h2>
          </div>

          {actualMsg && (
            <div className="p-2.5 rounded-xl bg-[#DCFCE7] text-[#14532D] text-xs font-medium">
              {actualMsg}
            </div>
          )}

          <div>
            <label className="block text-xs font-medium mb-1">{t('common.selectFarm')}</label>
            <select
              value={actualForm.farm_id}
              onChange={(e) => setActualForm({ ...actualForm, farm_id: e.target.value })}
              className="w-full rounded-xl border border-gray-300 px-3 py-2 text-sm bg-white"
            >
              <option value="">Unlinked</option>
              {farms.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.name}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-xs font-medium mb-1">Crop</label>
              <input
                type="text"
                required
                value={actualForm.crop_name}
                onChange={(e) => setActualForm({ ...actualForm, crop_name: e.target.value })}
                className="w-full rounded-xl border border-gray-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Year</label>
              <input
                type="number"
                required
                value={actualForm.crop_year}
                onChange={(e) =>
                  setActualForm({ ...actualForm, crop_year: Number(e.target.value) })
                }
                className="w-full rounded-xl border border-gray-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-xs font-medium mb-1">Area (ha)</label>
              <input
                type="number"
                step="0.01"
                required
                value={actualForm.area_hectares}
                onChange={(e) =>
                  setActualForm({ ...actualForm, area_hectares: Number(e.target.value) })
                }
                className="w-full rounded-xl border border-gray-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Harvest (tonnes)</label>
              <input
                type="number"
                step="0.01"
                required
                value={actualForm.actual_production_tonnes}
                onChange={(e) =>
                  setActualForm({
                    ...actualForm,
                    actual_production_tonnes: Number(e.target.value),
                  })
                }
                className="w-full rounded-xl border border-gray-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={savingActual}
            className="w-full py-2.5 rounded-xl bg-[#8B5228] hover:bg-[#70411F] text-white font-semibold text-sm min-h-[44px]"
          >
            {savingActual ? t('common.loading') : t('yield.saveActualBtn')}
          </button>
        </form>
      </div>

      {result && (
        <div className="bg-white border border-gray-200 rounded-2xl p-6 space-y-6 shadow-sm">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="p-4 rounded-xl bg-[#DCFCE7]">
              <div className="text-xs font-medium text-[#14532D]">{t('yield.predictedYield')}</div>
              <div className="text-2xl font-bold text-[#14532D] mt-1">
                {result.predicted_yield_t_ha.toFixed(2)} t/ha
              </div>
            </div>
            <div className="p-4 rounded-xl bg-[#F8FAF5] border border-gray-200">
              <div className="text-xs font-medium text-gray-600">{t('yield.totalProduction')}</div>
              <div className="text-2xl font-bold text-[#1F2937] mt-1">
                {result.predicted_production_tonnes.toFixed(2)} tonnes
              </div>
            </div>
            <div className="p-4 rounded-xl bg-[#F8FAF5] border border-gray-200">
              <div className="text-xs font-medium text-gray-600">
                {t('yield.uncertaintyRange')}
              </div>
              <div className="text-lg font-bold text-[#92400E] mt-1">
                {result.uncertainty_low_t_ha?.toFixed(2)} –{' '}
                {result.uncertainty_high_t_ha?.toFixed(2)} t/ha
              </div>
            </div>
            <div className="p-4 rounded-xl bg-[#F8FAF5] border border-gray-200">
              <div className="text-xs font-medium text-gray-600">{t('yield.historicalAvg')}</div>
              <div className="text-lg font-bold text-[#1F2937] mt-1">
                {result.historical_dataset_avg_t_ha != null
                  ? `${result.historical_dataset_avg_t_ha.toFixed(2)} t/ha`
                  : 'N/A'}
              </div>
            </div>
          </div>

          {scenarios.length > 0 && (
            <div className="p-4 rounded-xl bg-[#F8FAF5] border border-gray-200">
              <h3 className="font-bold text-[#14532D] mb-3">
                Rainfall Sensitivity Simulation (Model Predictions Across -30% to +30% Rainfall)
              </h3>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={scenarios}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar
                      dataKey="predicted_yield_t_ha"
                      name="Predicted Yield (t/ha)"
                      fill="#15803D"
                      radius={[6, 6, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <h3 className="font-bold text-[#14532D] mb-2">{t('yield.keyFactors')}</h3>
              <div className="space-y-2">
                {result.feature_importances.map((fi) => (
                  <div key={fi.feature} className="space-y-1">
                    <div className="flex items-center justify-between text-xs font-medium">
                      <span>{fi.feature}</span>
                      <span className="font-mono">{fi.importance.toFixed(3)}</span>
                    </div>
                    <div className="w-full h-2 rounded-full bg-gray-100 overflow-hidden">
                      <div
                        className="h-full bg-[#15803D]"
                        style={{ width: `${Math.min(100, Math.max(8, fi.importance * 100))}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
              <p className="text-xs text-gray-500 mt-3">
                Model: {result.model_name} (v{result.model_version}) — distinct from actual recorded
                harvests.
              </p>
            </div>

            <div>
              <h3 className="font-bold text-[#14532D] mb-2">Agronomic Insights</h3>
              <ul className="text-sm text-gray-700 space-y-1.5 list-disc pl-4">
                {result.insights.map((ins) => (
                  <li key={ins}>{ins}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
