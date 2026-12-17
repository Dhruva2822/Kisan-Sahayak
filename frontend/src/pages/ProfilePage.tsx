import React, { useEffect, useState } from 'react';
import { api, getErrorMessage } from '../services/api';
import { useAuth } from '../hooks/useAuth';
import { useI18n } from '../hooks/useI18n';

export const ProfilePage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const { t, setLang } = useI18n();

  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    phone: user?.phone || '',
    state: user?.state || '',
    district: user?.district || '',
    preferred_language: (user?.preferred_language || 'en') as 'en' | 'te',
    default_area_unit: (user?.preferences?.default_area_unit || 'hectares') as 'hectares' | 'acres',
    location_name: user?.preferences?.location_name || '',
  });
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    if (user) {
      setForm({
        full_name: user.full_name,
        phone: user.phone || '',
        state: user.state || '',
        district: user.district || '',
        preferred_language: user.preferred_language,
        default_area_unit:
          (user.preferences?.default_area_unit as 'hectares' | 'acres') || 'hectares',
        location_name: user.preferences?.location_name || '',
      });
    }
  }, [user]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMessage('');
    setError('');
    try {
      await api.put('/auth/profile', form);
      setLang(form.preferred_language);
      await refreshUser();
      setMessage('Profile updated successfully.');
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#1E3B23]">{t('profile.title')}</h1>
        <p className="text-sm text-gray-600 mt-1">{user?.email}</p>
      </div>

      {message && (
        <div className="p-3 rounded-xl bg-[#EBF2EA] text-[#1E3B23] text-sm font-medium">
          {message}
        </div>
      )}
      {error && (
        <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-sm">
          {error}
        </div>
      )}

      <form
        onSubmit={handleSave}
        className="bg-white border border-gray-200 rounded-2xl p-6 space-y-4"
      >
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            {t('auth.fullName')}
          </label>
          <input
            type="text"
            required
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            className="w-full rounded-xl border border-gray-300 px-3.5 py-2.5"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              {t('auth.state')}
            </label>
            <input
              type="text"
              value={form.state}
              onChange={(e) => setForm({ ...form, state: e.target.value })}
              className="w-full rounded-xl border border-gray-300 px-3.5 py-2.5"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              {t('auth.district')}
            </label>
            <input
              type="text"
              value={form.district}
              onChange={(e) => setForm({ ...form, district: e.target.value })}
              className="w-full rounded-xl border border-gray-300 px-3.5 py-2.5"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              {t('auth.phone')}
            </label>
            <input
              type="tel"
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              className="w-full rounded-xl border border-gray-300 px-3.5 py-2.5"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              {t('auth.preferredLanguage')}
            </label>
            <select
              value={form.preferred_language}
              onChange={(e) =>
                setForm({ ...form, preferred_language: e.target.value as 'en' | 'te' })
              }
              className="w-full rounded-xl border border-gray-300 px-3.5 py-2.5 bg-white"
            >
              <option value="en">English</option>
              <option value="te">తెలుగు (Telugu)</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Default Area Unit
            </label>
            <select
              value={form.default_area_unit}
              onChange={(e) =>
                setForm({ ...form, default_area_unit: e.target.value as 'hectares' | 'acres' })
              }
              className="w-full rounded-xl border border-gray-300 px-3.5 py-2.5 bg-white"
            >
              <option value="hectares">Hectares</option>
              <option value="acres">Acres</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Weather Location Label
            </label>
            <input
              type="text"
              placeholder="e.g. Warangal, Telangana"
              value={form.location_name}
              onChange={(e) => setForm({ ...form, location_name: e.target.value })}
              className="w-full rounded-xl border border-gray-300 px-3.5 py-2.5"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={saving}
          className="px-6 py-3 rounded-xl bg-[#2D5A34] hover:bg-[#1E3B23] text-white font-semibold min-h-[48px] disabled:opacity-60"
        >
          {saving ? t('common.loading') : t('profile.updateBtn')}
        </button>
      </form>
    </div>
  );
};
