import React, { useEffect, useState } from 'react';
import { Download, Printer } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';
import { useI18n } from '../hooks/useI18n';
import type { Farm } from './FarmsPage';

interface AnalyticsPayload {
  kpis: Record<string, number | string | null>;
  charts: {
    historical_yield_trend: { year: number; actual_yield_t_ha: number }[];
    crop_production_comparison: { crop: string; actual_tonnes: number; predicted_tonnes: number }[];
    disease_distribution: { name: string; value: number }[];
    soil_nutrients: { parameter: string; value: number; unit?: string; status: string }[];
    seasonal_comparison: {
      season: string;
      actual_yield_t_ha: number | null;
      predicted_yield_t_ha: number | null;
    }[];
    farm_wise_analysis: {
      farm_name: string;
      actual_avg_t_ha: number;
      predicted_avg_t_ha: number;
    }[];
  };
}

const PIE_COLORS = ['#15803D', '#92400E', '#6B7280'];

export const AnalyticsPage: React.FC = () => {
  const { t } = useI18n();
  const [farms, setFarms] = useState<Farm[]>([]);
  const [filters, setFilters] = useState({
    farm_id: '',
    crop: '',
    season: '',
    year: '',
    location: '',
  });
  const [data, setData] = useState<AnalyticsPayload | null>(null);
  const [loading, setLoading] = useState(true);

  const loadAnalytics = async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (filters.farm_id) params.farm_id = filters.farm_id;
      if (filters.crop) params.crop = filters.crop;
      if (filters.season) params.season = filters.season;
      if (filters.year) params.year = filters.year;
      if (filters.location) params.location = filters.location;

      const res = await api.get<AnalyticsPayload>('/dashboard', { params });
      setData(res.data);
    } catch {
      // handled gracefully with empty state
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    api
      .get<Farm[]>('/farms')
      .then((res) => setFarms(res.data))
      .catch(() => {});
    void loadAnalytics();
  }, []);

  const handleExportCsv = async () => {
    const res = await api.get('/reports/export', {
      params: filters.farm_id ? { farm_id: filters.farm_id } : undefined,
      responseType: 'blob',
    });
    const url = URL.createObjectURL(res.data as Blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'agrisense_report.csv';
    link.click();
    URL.revokeObjectURL(url);
  };

  const charts = data?.charts;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#14532D]">{t('analytics.title')}</h1>
          <p className="text-sm text-gray-600 mt-1">{t('analytics.subtitle')}</p>
        </div>

        <div className="no-print flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => void handleExportCsv()}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#15803D] text-white text-sm font-semibold min-h-[44px]"
          >
            <Download className="h-4 w-4" />
            <span>{t('common.exportCsv')}</span>
          </button>
          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-gray-300 bg-white text-gray-700 text-sm font-semibold min-h-[44px]"
          >
            <Printer className="h-4 w-4" />
            <span>{t('common.printReport')}</span>
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="no-print bg-white border border-gray-200 rounded-2xl p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 items-end">
        <div>
          <label className="block text-xs font-medium mb-1">{t('common.selectFarm')}</label>
          <select
            value={filters.farm_id}
            onChange={(e) => setFilters({ ...filters, farm_id: e.target.value })}
            className="w-full rounded-xl border border-gray-300 px-3 py-2 text-sm bg-white"
          >
            <option value="">{t('common.allFarms')}</option>
            {farms.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Crop</label>
          <input
            type="text"
            placeholder="e.g. Rice"
            value={filters.crop}
            onChange={(e) => setFilters({ ...filters, crop: e.target.value })}
            className="w-full rounded-xl border border-gray-300 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Season</label>
          <select
            value={filters.season}
            onChange={(e) => setFilters({ ...filters, season: e.target.value })}
            className="w-full rounded-xl border border-gray-300 px-3 py-2 text-sm bg-white"
          >
            <option value="">All Seasons</option>
            <option value="Kharif">Kharif</option>
            <option value="Rabi">Rabi</option>
            <option value="Summer">Summer</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Year</label>
          <input
            type="number"
            placeholder="e.g. 2026"
            value={filters.year}
            onChange={(e) => setFilters({ ...filters, year: e.target.value })}
            className="w-full rounded-xl border border-gray-300 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Location</label>
          <input
            type="text"
            placeholder="State / District"
            value={filters.location}
            onChange={(e) => setFilters({ ...filters, location: e.target.value })}
            className="w-full rounded-xl border border-gray-300 px-3 py-2 text-sm"
          />
        </div>
        <button
          type="button"
          onClick={() => void loadAnalytics()}
          className="px-4 py-2 rounded-xl bg-[#14532D] text-white text-sm font-semibold min-h-[40px]"
        >
          Apply Filters
        </button>
      </div>

      {loading ? (
        <div className="text-sm text-gray-500">{t('common.loading')}</div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-white border border-gray-200 rounded-2xl p-5">
            <h2 className="font-bold text-[#14532D] mb-4">Historical Crop Yield Trend (t/ha)</h2>
            {charts?.historical_yield_trend.length ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={charts.historical_yield_trend}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="year" />
                    <YAxis />
                    <Tooltip />
                    <Line
                      type="monotone"
                      dataKey="actual_yield_t_ha"
                      name="Actual Yield (t/ha)"
                      stroke="#15803D"
                      strokeWidth={2.5}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <EmptyChart text={t('common.noData')} />
            )}
          </div>

          <div className="bg-white border border-gray-200 rounded-2xl p-5">
            <h2 className="font-bold text-[#14532D] mb-4">
              Actual vs Predicted Production by Crop (tonnes)
            </h2>
            {charts?.crop_production_comparison.length ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.crop_production_comparison}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="crop" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="actual_tonnes" name="Actual (t)" fill="#92400E" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="predicted_tonnes" name="Predicted (t)" fill="#15803D" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <EmptyChart text={t('common.noData')} />
            )}
          </div>

          <div className="bg-white border border-gray-200 rounded-2xl p-5">
            <h2 className="font-bold text-[#14532D] mb-4">Disease Detection Distribution</h2>
            {charts?.disease_distribution.length ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={charts.disease_distribution}
                      dataKey="value"
                      nameKey="name"
                      innerRadius={55}
                      outerRadius={88}
                    >
                      {charts.disease_distribution.map((entry, idx) => (
                        <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <EmptyChart text={t('common.noData')} />
            )}
          </div>

          <div className="bg-white border border-gray-200 rounded-2xl p-5">
            <h2 className="font-bold text-[#14532D] mb-4">Seasonal Productivity Comparison (t/ha)</h2>
            {charts?.seasonal_comparison.length ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.seasonal_comparison}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="season" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="actual_yield_t_ha" name="Actual t/ha" fill="#92400E" />
                    <Bar dataKey="predicted_yield_t_ha" name="Predicted t/ha" fill="#15803D" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <EmptyChart text={t('common.noData')} />
            )}
          </div>

          <div className="bg-white border border-gray-200 rounded-2xl p-5">
            <h2 className="font-bold text-[#14532D] mb-4">Latest Soil Nutrient Levels</h2>
            {charts?.soil_nutrients.length ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.soil_nutrients}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="parameter" tick={{ fontSize: 10 }} />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="value" fill="#15803D" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <EmptyChart text={t('common.noData')} />
            )}
          </div>

          <div className="bg-white border border-gray-200 rounded-2xl p-5">
            <h2 className="font-bold text-[#14532D] mb-4">Farm-wise Productivity (t/ha)</h2>
            {charts?.farm_wise_analysis.length ? (
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.farm_wise_analysis}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="farm_name" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="actual_avg_t_ha" name="Actual Avg" fill="#92400E" />
                    <Bar dataKey="predicted_avg_t_ha" name="Predicted Avg" fill="#15803D" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <EmptyChart text={t('common.noData')} />
            )}
          </div>
        </div>
      )}
    </div>
  );
};

const EmptyChart: React.FC<{ text: string }> = ({ text }) => (
  <div className="h-52 flex items-center justify-center rounded-xl bg-[#F8FAF5] border border-dashed border-gray-200 text-sm text-gray-500">
    {text}
  </div>
);
