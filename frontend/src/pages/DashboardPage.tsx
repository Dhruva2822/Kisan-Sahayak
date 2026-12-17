import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  Download,
  Printer,
  Sprout,
  Tractor,
  TrendingUp,
} from 'lucide-react';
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
import { useAuth } from '../hooks/useAuth';
import { useI18n } from '../hooks/useI18n';
import type { Farm } from './FarmsPage';

interface DashboardData {
  kpis: {
    total_farms: number;
    total_analyses: number;
    healthy_crop_records: number;
    diseased_crop_records: number;
    inconclusive_records: number;
    latest_soil_health?: string | null;
    avg_estimated_yield_t_ha?: number | null;
  };
  charts: {
    historical_yield_trend: { year: number; actual_yield_t_ha: number }[];
    crop_production_comparison: { crop: string; actual_tonnes: number; predicted_tonnes: number }[];
    disease_distribution: { name: string; value: number }[];
    soil_nutrients: { parameter: string; value: number; status: string }[];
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
  recent_activities: { type: string; title: string; status: string; created_at: string }[];
}

interface RecommendationItem {
  id: number;
  category: string;
  severity: string;
  title: string;
  message: string;
  trigger_explanation: string;
}

const PIE_COLORS = ['#2D5A34', '#8B5228', '#78716C'];

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const { t } = useI18n();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab = searchParams.get('tab') === 'trends' ? 'trends' : 'overview';

  const [data, setData] = useState<DashboardData | null>(null);
  const [alerts, setAlerts] = useState<RecommendationItem[]>([]);
  const [farms, setFarms] = useState<Farm[]>([]);
  const [filters, setFilters] = useState({ farm_id: '', crop: '', season: '', year: '' });
  const [loading, setLoading] = useState(true);

  const loadDashboard = async (customFilters = filters) => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (customFilters.farm_id) params.farm_id = customFilters.farm_id;
      if (customFilters.crop) params.crop = customFilters.crop;
      if (customFilters.season) params.season = customFilters.season;
      if (customFilters.year) params.year = customFilters.year;

      const res = await api.get<DashboardData>('/dashboard', { params });
      setData(res.data);
      if (!customFilters.farm_id && !customFilters.crop) {
        localStorage.setItem('agrisense_cached_dashboard', JSON.stringify(res.data));
      }
    } catch {
      const cached = localStorage.getItem('agrisense_cached_dashboard');
      if (cached) setData(JSON.parse(cached) as DashboardData);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadDashboard();
    api
      .get<Farm[]>('/farms')
      .then((res) => setFarms(res.data))
      .catch(() => {});
    api
      .get<RecommendationItem[]>('/recommendations', { params: { refresh: false } })
      .then((res) => setAlerts(res.data))
      .catch(() => {});
  }, []);

  const handleExportCsv = async () => {
    const res = await api.get('/reports/export', {
      params: filters.farm_id ? { farm_id: filters.farm_id } : undefined,
      responseType: 'blob',
    });
    const url = URL.createObjectURL(res.data as Blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'kisan_sahayak_trends.csv';
    link.click();
    URL.revokeObjectURL(url);
  };

  if (loading && !data) {
    return <div className="text-sm text-gray-500">{t('common.loading')}</div>;
  }

  const kpis = data?.kpis;
  const charts = data?.charts;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#1E3B23]">
            {user ? `Namaste, ${user.full_name}` : t('dashboard.title')}
          </h1>
          <p className="text-sm text-gray-600">
            {user?.district ? `${user.district}, ${user.state || ''}` : t('dashboard.title')}
          </p>
        </div>

        {/* Overview | Trends Switch */}
        <div className="no-print inline-flex rounded-xl border border-[#D6D3C7] bg-white p-1 self-start">
          <button
            type="button"
            onClick={() => setSearchParams({})}
            className={`px-4 py-2 rounded-lg text-sm font-semibold transition-colors ${
              activeTab === 'overview'
                ? 'bg-[#2D5A34] text-white'
                : 'text-gray-700 hover:bg-[#FAF8F2]'
            }`}
          >
            {t('dashboard.overviewTab')}
          </button>
          <button
            type="button"
            onClick={() => setSearchParams({ tab: 'trends' })}
            className={`px-4 py-2 rounded-lg text-sm font-semibold transition-colors ${
              activeTab === 'trends'
                ? 'bg-[#2D5A34] text-white'
                : 'text-gray-700 hover:bg-[#FAF8F2]'
            }`}
          >
            {t('dashboard.trendsTab')}
          </button>
        </div>
      </div>

      {activeTab === 'overview' ? (
        <>
          {/* KPI Summary Cards */}
          <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-3 md:gap-4">
            <div className="bg-white border border-[#E2E0D6] border-l-4 border-l-[#2D5A34] rounded-xl p-4">
              <div className="flex items-center gap-1.5 text-xs font-medium text-gray-500">
                <Tractor className="h-4 w-4 text-[#2D5A34]" />
                <span>{t('dashboard.totalFarms')}</span>
              </div>
              <div className="text-2xl font-bold text-[#1E3B23] mt-2">
                {kpis?.total_farms ?? 0}
              </div>
            </div>

            <div className="bg-white border border-[#E2E0D6] border-l-4 border-l-[#1E3B23] rounded-xl p-4">
              <div className="flex items-center gap-1.5 text-xs font-medium text-gray-500">
                <Activity className="h-4 w-4 text-[#2D5A34]" />
                <span>{t('dashboard.totalAnalyses')}</span>
              </div>
              <div className="text-2xl font-bold text-[#262924] mt-2">
                {kpis?.total_analyses ?? 0}
              </div>
            </div>

            <div className="bg-white border border-[#E2E0D6] border-l-4 border-l-[#2D5A34] rounded-xl p-4">
              <div className="text-xs font-medium text-gray-500">
                {t('dashboard.healthyRecords')}
              </div>
              <div className="text-2xl font-bold text-[#2D5A34] mt-2">
                {kpis?.healthy_crop_records ?? 0}
              </div>
            </div>

            <div className="bg-white border border-[#E2E0D6] border-l-4 border-l-[#8B5228] rounded-xl p-4">
              <div className="text-xs font-medium text-gray-500">
                {t('dashboard.diseasedRecords')}
              </div>
              <div className="text-2xl font-bold text-[#8B5228] mt-2">
                {kpis?.diseased_crop_records ?? 0}
              </div>
            </div>

            <div className="bg-white border border-[#E2E0D6] rounded-xl p-4">
              <div className="text-xs font-medium text-gray-500">{t('dashboard.latestSoil')}</div>
              <div className="text-sm font-bold text-[#1E3B23] mt-2 line-clamp-2">
                {kpis?.latest_soil_health || '—'}
              </div>
            </div>

            <div className="bg-white border border-[#E2E0D6] rounded-xl p-4">
              <div className="flex items-center gap-1.5 text-xs font-medium text-gray-500">
                <TrendingUp className="h-4 w-4 text-[#2D5A34]" />
                <span>{t('dashboard.estimatedProductivity')}</span>
              </div>
              <div className="text-2xl font-bold text-[#1E3B23] mt-2">
                {kpis?.avg_estimated_yield_t_ha != null
                  ? `${kpis.avg_estimated_yield_t_ha} t/ha`
                  : '—'}
              </div>
            </div>
          </div>

          {/* Urgent Alerts & Pending Actions + Recent Activity */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white border border-[#E2E0D6] rounded-2xl p-5 space-y-3">
              <h2 className="font-bold text-[#1E3B23] flex items-center gap-2">
                <AlertTriangle className="h-5 w-5 text-[#8B5228]" />
                <span>{t('dashboard.urgentAlerts')}</span>
              </h2>
              {alerts.length > 0 ? (
                <div className="space-y-2.5">
                  {alerts.slice(0, 4).map((a) => (
                    <div
                      key={a.id}
                      className="p-3.5 rounded-xl border border-[#E2E0D6] bg-[#FAF8F2] space-y-1"
                    >
                      <div className="font-semibold text-sm text-[#262924]">{a.title}</div>
                      <p className="text-xs text-gray-600">{a.message}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-gray-500 py-4">
                  No pending urgent alerts right now.
                </p>
              )}
            </div>

            <div className="bg-white border border-[#E2E0D6] rounded-2xl p-5">
              <h2 className="font-bold text-[#1E3B23] mb-3">{t('dashboard.recentActivities')}</h2>
              {data?.recent_activities.length ? (
                <div className="divide-y divide-[#E2E0D6]">
                  {data.recent_activities.map((act, idx) => (
                    <div
                      key={`${act.created_at}-${idx}`}
                      className="py-2.5 flex items-center justify-between gap-3"
                    >
                      <div className="flex items-center gap-2.5 min-w-0">
                        <Sprout className="h-4 w-4 text-[#2D5A34] shrink-0" />
                        <span className="text-sm font-medium text-[#262924] truncate">
                          {act.title}
                        </span>
                      </div>
                      <span className="text-xs text-gray-500 shrink-0">
                        {new Date(act.created_at).toLocaleDateString()}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="py-6 text-center text-sm text-gray-500">{t('common.noData')}</div>
              )}
            </div>
          </div>
        </>
      ) : (
        /* Trends Tab (Seasonal Comparisons & Analytics) */
        <div className="space-y-6">
          <div className="no-print bg-white border border-[#E2E0D6] rounded-2xl p-4 flex flex-col lg:flex-row lg:items-end justify-between gap-3">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 flex-1">
              <select
                value={filters.farm_id}
                onChange={(e) => setFilters({ ...filters, farm_id: e.target.value })}
                className="rounded-xl border border-[#D6D3C7] px-3 py-2 text-sm bg-white"
              >
                <option value="">{t('common.allFarms')}</option>
                {farms.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name}
                  </option>
                ))}
              </select>
              <input
                type="text"
                placeholder="Crop (e.g. Rice)"
                value={filters.crop}
                onChange={(e) => setFilters({ ...filters, crop: e.target.value })}
                className="rounded-xl border border-[#D6D3C7] px-3 py-2 text-sm"
              />
              <select
                value={filters.season}
                onChange={(e) => setFilters({ ...filters, season: e.target.value })}
                className="rounded-xl border border-[#D6D3C7] px-3 py-2 text-sm bg-white"
              >
                <option value="">All Seasons</option>
                <option value="Kharif">Kharif</option>
                <option value="Rabi">Rabi</option>
                <option value="Summer">Summer</option>
              </select>
              <button
                type="button"
                onClick={() => void loadDashboard(filters)}
                className="px-4 py-2 rounded-xl bg-[#2D5A34] text-white text-sm font-semibold"
              >
                Apply
              </button>
            </div>

            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => void handleExportCsv()}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#EBF2EA] text-[#1E3B23] text-sm font-semibold"
              >
                <Download className="h-4 w-4" />
                <span>{t('common.exportCsv')}</span>
              </button>
              <button
                type="button"
                onClick={() => window.print()}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-[#D6D3C7] bg-white text-sm font-semibold"
              >
                <Printer className="h-4 w-4" />
                <span>{t('common.printReport')}</span>
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white border border-[#E2E0D6] rounded-2xl p-5">
              <h2 className="font-bold text-[#1E3B23] mb-4">
                Seasonal Productivity Comparison (t/ha)
              </h2>
              {charts?.seasonal_comparison.length ? (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={charts.seasonal_comparison}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="season" />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="actual_yield_t_ha" name="Actual t/ha" fill="#8B5228" />
                      <Bar dataKey="predicted_yield_t_ha" name="Predicted t/ha" fill="#2D5A34" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <EmptyChart text={t('common.noData')} />
              )}
            </div>

            <div className="bg-white border border-[#E2E0D6] rounded-2xl p-5">
              <h2 className="font-bold text-[#1E3B23] mb-4">
                Historical Crop Yield Trend (t/ha)
              </h2>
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
                        stroke="#2D5A34"
                        strokeWidth={2.5}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <EmptyChart text={t('common.noData')} />
              )}
            </div>

            <div className="bg-white border border-[#E2E0D6] rounded-2xl p-5">
              <h2 className="font-bold text-[#1E3B23] mb-4">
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
                      <Bar dataKey="actual_tonnes" name="Actual (t)" fill="#8B5228" />
                      <Bar dataKey="predicted_tonnes" name="Predicted (t)" fill="#2D5A34" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <EmptyChart text={t('common.noData')} />
              )}
            </div>

            <div className="bg-white border border-[#E2E0D6] rounded-2xl p-5">
              <h2 className="font-bold text-[#1E3B23] mb-4">Disease Scan Distribution</h2>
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
          </div>
        </div>
      )}
    </div>
  );
};

const EmptyChart: React.FC<{ text: string }> = ({ text }) => (
  <div className="h-52 flex items-center justify-center rounded-xl bg-[#FAF8F2] border border-dashed border-[#D6D3C7] text-sm text-gray-500">
    {text}
  </div>
);
