import React, { useEffect, useState } from 'react';
import { Calendar, Edit3, Plus, Sprout, Trash2 } from 'lucide-react';
import { api, getErrorMessage } from '../services/api';
import { useI18n } from '../hooks/useI18n';

export interface Farm {
  id: number;
  name: string;
  state: string;
  district: string;
  village?: string | null;
  area_hectares: number;
  soil_type?: string | null;
  irrigation_type?: string | null;
  primary_crop?: string | null;
  season?: string | null;
  created_at: string;
}

interface CropPlotRecord {
  id: number;
  farm_id: number;
  crop_name: string;
  season: string;
  crop_year: number;
  sowing_date?: string | null;
  harvest_date?: string | null;
  area_hectares: number;
  status: string;
  notes?: string | null;
}

const emptyForm = {
  name: '',
  state: 'Telangana',
  district: '',
  village: '',
  area_hectares: 1.5,
  soil_type: 'Red Loamy',
  irrigation_type: 'Canal / Borewell',
  primary_crop: 'Rice',
  season: 'Kharif',
};

export const FarmsPage: React.FC = () => {
  const { t } = useI18n();
  const [farms, setFarms] = useState<Farm[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState(emptyForm);

  // Per-farm plot / planting date management
  const [selectedFarmForCrops, setSelectedFarmForCrops] = useState<Farm | null>(null);
  const [cropRecords, setCropRecords] = useState<CropPlotRecord[]>([]);
  const [cropForm, setCropForm] = useState({
    crop_name: 'Rice',
    season: 'Kharif',
    crop_year: new Date().getFullYear(),
    sowing_date: '',
    harvest_date: '',
    area_hectares: 1.0,
    notes: '',
  });

  const loadFarms = async () => {
    setLoading(true);
    try {
      const res = await api.get<Farm[]>('/farms');
      setFarms(res.data);
      localStorage.setItem('agrisense_cached_farms', JSON.stringify(res.data));
    } catch (err) {
      const cached = localStorage.getItem('agrisense_cached_farms');
      if (cached && !navigator.onLine) {
        setFarms(JSON.parse(cached) as Farm[]);
      } else {
        setError(getErrorMessage(err));
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadFarms();
  }, []);

  const loadCropRecords = async (farm: Farm) => {
    setSelectedFarmForCrops(farm);
    setCropForm((prev) => ({
      ...prev,
      crop_name: farm.primary_crop || 'Rice',
      season: farm.season || 'Kharif',
      area_hectares: farm.area_hectares,
    }));
    try {
      const res = await api.get<CropPlotRecord[]>(`/farms/${farm.id}/crops`);
      setCropRecords(res.data);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleAddCropRecord = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFarmForCrops) return;
    try {
      await api.post(`/farms/${selectedFarmForCrops.id}/crops`, {
        ...cropForm,
        sowing_date: cropForm.sowing_date || null,
        harvest_date: cropForm.harvest_date || null,
      });
      await loadCropRecords(selectedFarmForCrops);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      if (editingId) {
        await api.put(`/farms/${editingId}`, form);
      } else {
        await api.post('/farms', form);
      }
      setShowForm(false);
      setEditingId(null);
      setForm(emptyForm);
      await loadFarms();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const startEdit = (farm: Farm) => {
    setEditingId(farm.id);
    setForm({
      name: farm.name,
      state: farm.state,
      district: farm.district,
      village: farm.village || '',
      area_hectares: farm.area_hectares,
      soil_type: farm.soil_type || 'Red Loamy',
      irrigation_type: farm.irrigation_type || 'Rainfed',
      primary_crop: farm.primary_crop || 'Rice',
      season: farm.season || 'Kharif',
    });
    setShowForm(true);
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm('Delete this farm record?')) return;
    try {
      await api.delete(`/farms/${id}`);
      if (selectedFarmForCrops?.id === id) setSelectedFarmForCrops(null);
      await loadFarms();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <h1 className="text-2xl font-bold text-[#1E3B23]">{t('farms.title')}</h1>
        <button
          type="button"
          onClick={() => {
            setEditingId(null);
            setForm(emptyForm);
            setShowForm((v) => !v);
          }}
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-[#2D5A34] hover:bg-[#1E3B23] text-white font-semibold min-h-[44px]"
        >
          <Plus className="h-5 w-5" />
          <span>{t('farms.addFarm')}</span>
        </button>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
          {error}
        </div>
      )}

      {showForm && (
        <form
          onSubmit={handleSubmit}
          className="bg-white border border-[#E2E0D6] rounded-2xl p-6 space-y-4"
        >
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">{t('farms.farmName')}</label>
              <input
                type="text"
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2.5"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">{t('auth.state')}</label>
              <input
                type="text"
                required
                value={form.state}
                onChange={(e) => setForm({ ...form, state: e.target.value })}
                className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2.5"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">{t('auth.district')}</label>
              <input
                type="text"
                required
                value={form.district}
                onChange={(e) => setForm({ ...form, district: e.target.value })}
                className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2.5"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">{t('farms.area')}</label>
              <input
                type="number"
                step="0.01"
                min="0.01"
                required
                value={form.area_hectares}
                onChange={(e) => setForm({ ...form, area_hectares: Number(e.target.value) })}
                className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2.5"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">{t('farms.soilType')}</label>
              <select
                value={form.soil_type}
                onChange={(e) => setForm({ ...form, soil_type: e.target.value })}
                className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2.5 bg-white"
              >
                <option value="Red Loamy">Red Loamy</option>
                <option value="Black Cotton">Black Cotton (Vertisol)</option>
                <option value="Alluvial">Alluvial</option>
                <option value="Sandy Loam">Sandy Loam</option>
                <option value="Clay Loam">Clay Loam</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">{t('farms.primaryCrop')}</label>
              <input
                type="text"
                value={form.primary_crop}
                onChange={(e) => setForm({ ...form, primary_crop: e.target.value })}
                className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2.5"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">{t('farms.season')}</label>
              <select
                value={form.season}
                onChange={(e) => setForm({ ...form, season: e.target.value })}
                className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2.5 bg-white"
              >
                <option value="Kharif">Kharif</option>
                <option value="Rabi">Rabi</option>
                <option value="Summer">Summer</option>
                <option value="Whole Year">Whole Year</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">{t('farms.irrigation')}</label>
              <input
                type="text"
                value={form.irrigation_type}
                onChange={(e) => setForm({ ...form, irrigation_type: e.target.value })}
                className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2.5"
              />
            </div>
          </div>

          <div className="flex gap-3">
            <button
              type="submit"
              className="px-5 py-2.5 rounded-xl bg-[#2D5A34] text-white font-semibold min-h-[44px]"
            >
              {t('common.save')}
            </button>
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="px-5 py-2.5 rounded-xl border border-[#D6D3C7] text-gray-700 font-medium min-h-[44px]"
            >
              {t('common.cancel')}
            </button>
          </div>
        </form>
      )}

      {loading ? (
        <div className="text-sm text-gray-500">{t('common.loading')}</div>
      ) : farms.length === 0 ? (
        <div className="bg-white border border-dashed border-[#D6D3C7] rounded-2xl p-8 text-center text-gray-600">
          {t('common.noData')}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {farms.map((farm) => (
            <div
              key={farm.id}
              className="bg-white border border-[#E2E0D6] rounded-2xl p-5 flex flex-col justify-between"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Sprout className="h-5 w-5 text-[#2D5A34]" />
                    <h2 className="font-bold text-lg text-[#1E3B23]">{farm.name}</h2>
                  </div>
                  <span className="px-2.5 py-0.5 rounded-full bg-[#EBF2EA] text-[#1E3B23] text-xs font-semibold">
                    {farm.area_hectares} ha
                  </span>
                </div>
                <p className="text-sm text-gray-600 mt-1">
                  {farm.district}, {farm.state}
                </p>
                <div className="mt-4 space-y-1 text-sm text-gray-700">
                  <div>
                    <span className="font-medium">{t('farms.primaryCrop')}:</span>{' '}
                    {farm.primary_crop || '—'} ({farm.season || '—'})
                  </div>
                  <div>
                    <span className="font-medium">{t('farms.soilType')}:</span>{' '}
                    {farm.soil_type || '—'}
                  </div>
                  <div>
                    <span className="font-medium">{t('farms.irrigation')}:</span>{' '}
                    {farm.irrigation_type || '—'}
                  </div>
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-[#E2E0D6] flex flex-wrap justify-between gap-2">
                <button
                  type="button"
                  onClick={() => void loadCropRecords(farm)}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#EBF2EA] text-[#1E3B23] text-xs font-semibold"
                >
                  <Calendar className="h-3.5 w-3.5" />
                  <span>Plots &amp; Planting Dates</span>
                </button>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => startEdit(farm)}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-[#D6D3C7] text-xs hover:bg-[#FAF8F2]"
                  >
                    <Edit3 className="h-3.5 w-3.5" />
                    <span>{t('common.edit')}</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleDelete(farm.id)}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-red-200 text-red-700 text-xs hover:bg-red-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    <span>{t('common.delete')}</span>
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Plot / Crop Planting Date Drawer */}
      {selectedFarmForCrops && (
        <div className="bg-white border border-[#E2E0D6] rounded-2xl p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-lg text-[#1E3B23]">
              Planting &amp; Crop Schedule — {selectedFarmForCrops.name}
            </h2>
            <button
              type="button"
              onClick={() => setSelectedFarmForCrops(null)}
              className="text-sm text-gray-600 hover:underline"
            >
              Close
            </button>
          </div>

          <form onSubmit={handleAddCropRecord} className="grid grid-cols-1 sm:grid-cols-5 gap-3 items-end">
            <div>
              <label className="block text-xs font-medium mb-1">Crop</label>
              <input
                type="text"
                required
                value={cropForm.crop_name}
                onChange={(e) => setCropForm({ ...cropForm, crop_name: e.target.value })}
                className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Season</label>
              <select
                value={cropForm.season}
                onChange={(e) => setCropForm({ ...cropForm, season: e.target.value })}
                className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2 text-sm bg-white"
              >
                <option value="Kharif">Kharif</option>
                <option value="Rabi">Rabi</option>
                <option value="Summer">Summer</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Planting Date</label>
              <input
                type="date"
                value={cropForm.sowing_date}
                onChange={(e) => setCropForm({ ...cropForm, sowing_date: e.target.value })}
                className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Area (ha)</label>
              <input
                type="number"
                step="0.01"
                required
                value={cropForm.area_hectares}
                onChange={(e) =>
                  setCropForm({ ...cropForm, area_hectares: Number(e.target.value) })
                }
                className="w-full rounded-xl border border-[#D6D3C7] px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-[#2D5A34] text-white text-sm font-semibold min-h-[38px]"
            >
              Add Crop Log
            </button>
          </form>

          {cropRecords.length > 0 ? (
            <div className="divide-y divide-[#E2E0D6]">
              {cropRecords.map((cr) => (
                <div key={cr.id} className="py-2.5 flex flex-wrap justify-between text-sm gap-2">
                  <div>
                    <strong className="text-[#1E3B23]">{cr.crop_name}</strong> ({cr.season}{' '}
                    {cr.crop_year}) • {cr.area_hectares} ha
                  </div>
                  <div className="text-xs text-gray-600">
                    Planted: {cr.sowing_date || 'Unspecified'}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-gray-500">No planting logs recorded for this farm yet.</p>
          )}
        </div>
      )}
    </div>
  );
};
