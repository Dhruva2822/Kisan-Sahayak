import React, { useEffect, useState } from 'react';
import { Download, Eye, Trash2, X } from 'lucide-react';
import { api, getErrorMessage } from '../services/api';
import { useI18n } from '../hooks/useI18n';
import type { Farm } from './FarmsPage';

interface HistoryItem {
  id: number;
  record_type: 'disease' | 'soil' | 'yield_prediction' | 'actual_yield';
  farm_id?: number | null;
  title: string;
  summary: string;
  image_url?: string | null;
  gradcam_url?: string | null;
  details?: Record<string, unknown>;
  created_at: string;
}

export const HistoryPage: React.FC = () => {
  const { t } = useI18n();
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [farms, setFarms] = useState<Farm[]>([]);
  const [filterType, setFilterType] = useState('');
  const [filterFarm, setFilterFarm] = useState('');
  const [filterDate, setFilterDate] = useState('');
  const [selectedRecord, setSelectedRecord] = useState<HistoryItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadHistory = async () => {
    setLoading(true);
    setError('');
    try {
      const params: Record<string, string> = {};
      if (filterType) params.record_type = filterType;
      if (filterFarm) params.farm_id = filterFarm;
      const res = await api.get<{ items: HistoryItem[] }>('/history', { params });
      let rows = res.data.items;
      if (filterDate) {
        rows = rows.filter((r) => r.created_at.slice(0, 10) === filterDate);
      }
      setItems(rows);
      if (!filterType && !filterFarm && !filterDate) {
        localStorage.setItem('agrisense_cached_history', JSON.stringify(rows));
      }
    } catch (err) {
      const cached = localStorage.getItem('agrisense_cached_history');
      if (cached && !navigator.onLine) {
        setItems(JSON.parse(cached) as HistoryItem[]);
      } else {
        setError(getErrorMessage(err));
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    api
      .get<Farm[]>('/farms')
      .then((r) => setFarms(r.data))
      .catch(() => {});
  }, []);

  useEffect(() => {
    void loadHistory();
  }, [filterType, filterFarm, filterDate]);

  const handleDelete = async (type: string, id: number) => {
    if (!window.confirm('Delete this saved farm record?')) return;
    try {
      await api.delete(`/history/${type}/${id}`);
      if (selectedRecord?.id === id && selectedRecord?.record_type === type) {
        setSelectedRecord(null);
      }
      await loadHistory();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleExport = async () => {
    const res = await api.get('/reports/export', {
      params: filterFarm ? { farm_id: filterFarm } : undefined,
      responseType: 'blob',
    });
    const url = URL.createObjectURL(res.data as Blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'kisan_sahayak_records.csv';
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#1E3B23]">{t('history.title')}</h1>
          <p className="text-sm text-gray-600 mt-1">{t('history.subtitle')}</p>
        </div>
        <button
          type="button"
          onClick={() => void handleExport()}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#2D5A34] text-white text-sm font-semibold min-h-[44px]"
        >
          <Download className="h-4 w-4" />
          <span>{t('common.exportCsv')}</span>
        </button>
      </div>

      <div className="bg-white border border-[#E2E0D6] rounded-2xl p-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
        <select
          value={filterType}
          onChange={(e) => setFilterType(e.target.value)}
          className="rounded-xl border border-[#D6D3C7] px-3.5 py-2.5 text-sm bg-white"
        >
          <option value="">All Result Types</option>
          <option value="disease">Leaf Scans</option>
          <option value="soil">Soil Reports</option>
          <option value="yield_prediction">Yield Estimates</option>
          <option value="actual_yield">Actual Harvests</option>
        </select>

        <select
          value={filterFarm}
          onChange={(e) => setFilterFarm(e.target.value)}
          className="rounded-xl border border-[#D6D3C7] px-3.5 py-2.5 text-sm bg-white"
        >
          <option value="">{t('common.allFarms')}</option>
          {farms.map((f) => (
            <option key={f.id} value={f.id}>
              {f.name}
            </option>
          ))}
        </select>

        <input
          type="date"
          value={filterDate}
          onChange={(e) => setFilterDate(e.target.value)}
          className="rounded-xl border border-[#D6D3C7] px-3.5 py-2.5 text-sm"
        />
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="text-sm text-gray-500">{t('common.loading')}</div>
      ) : items.length === 0 ? (
        <div className="bg-white border border-dashed border-[#D6D3C7] rounded-2xl p-8 text-center text-gray-500">
          {t('common.noData')}
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((item) => (
            <div
              key={`${item.record_type}-${item.id}`}
              className="bg-white border border-[#E2E0D6] rounded-2xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
            >
              <div className="flex items-start gap-4">
                {item.image_url && (
                  <img
                    src={item.image_url}
                    alt={item.title}
                    className="h-16 w-16 rounded-xl object-cover border border-[#E2E0D6] shrink-0"
                  />
                )}
                <div>
                  <div className="flex items-center gap-2">
                    <span className="px-2.5 py-0.5 rounded-full bg-[#EBF2EA] text-[#1E3B23] text-xs font-semibold uppercase">
                      {item.record_type.replace('_', ' ')}
                    </span>
                    <span className="text-xs text-gray-500">
                      {new Date(item.created_at).toLocaleString()}
                    </span>
                  </div>
                  <h2 className="font-bold text-[#262924] mt-1">{item.title}</h2>
                  <p className="text-sm text-gray-600 mt-0.5">{item.summary}</p>
                </div>
              </div>

              <div className="flex items-center gap-2 self-start sm:self-center">
                <button
                  type="button"
                  onClick={() => setSelectedRecord(item)}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-[#D6D3C7] text-[#1E3B23] text-sm hover:bg-[#FAF8F2]"
                >
                  <Eye className="h-4 w-4" />
                  <span>Open</span>
                </button>
                <button
                  type="button"
                  onClick={() => void handleDelete(item.record_type, item.id)}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-red-200 text-red-700 text-sm hover:bg-red-50"
                >
                  <Trash2 className="h-4 w-4" />
                  <span>{t('common.delete')}</span>
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Reopen Record Modal */}
      {selectedRecord && (
        <div className="fixed inset-0 z-50 bg-black/45 flex items-center justify-center p-4">
          <div className="bg-white border border-[#E2E0D6] rounded-2xl max-w-2xl w-full max-h-[85vh] overflow-y-auto p-6 space-y-4">
            <div className="flex items-start justify-between gap-3 border-b border-[#E2E0D6] pb-3">
              <div>
                <h2 className="text-lg font-bold text-[#1E3B23]">{selectedRecord.title}</h2>
                <p className="text-xs text-gray-500">
                  {new Date(selectedRecord.created_at).toLocaleString()}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedRecord(null)}
                className="p-1.5 rounded-lg bg-[#FAF8F2]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <p className="text-sm text-gray-700">{selectedRecord.summary}</p>

            {(selectedRecord.image_url || selectedRecord.gradcam_url) && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {selectedRecord.image_url && (
                  <img
                    src={selectedRecord.image_url}
                    alt="Saved leaf"
                    className="rounded-xl border border-[#E2E0D6] max-h-56 object-contain w-full"
                  />
                )}
                {selectedRecord.gradcam_url && (
                  <img
                    src={selectedRecord.gradcam_url}
                    alt="Saved Grad-CAM"
                    className="rounded-xl border border-[#E2E0D6] max-h-56 object-contain w-full"
                  />
                )}
              </div>
            )}

            {selectedRecord.details && Object.keys(selectedRecord.details).length > 0 && (
              <pre className="p-3.5 rounded-xl bg-[#FAF8F2] border border-[#E2E0D6] text-xs text-gray-700 overflow-x-auto whitespace-pre-wrap">
                {JSON.stringify(selectedRecord.details, null, 2)}
              </pre>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
