import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Sprout } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { useI18n } from '../hooks/useI18n';
import { getErrorMessage } from '../services/api';
import { LanguageToggle } from '../components/LanguageToggle';

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const nextPath = searchParams.get('next') || '/dashboard';

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await login(email, password);
      navigate(nextPath);
    } catch (err) {
      setError(getErrorMessage(err, 'Login failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen relative bg-[#FAF8F2] flex flex-col justify-center px-4 py-8">
      <div
        aria-hidden="true"
        className="fixed inset-0 pointer-events-none bg-cover bg-center opacity-10"
        style={{ backgroundImage: "url('/images/farmer-hero.jpg')" }}
      />

      <div className="relative z-10 max-w-md w-full mx-auto bg-white border border-[#E2E0D6] rounded-2xl p-6 md:p-8 shadow-sm">
        <div className="flex items-center justify-between mb-6">
          <Link to="/" className="flex items-center gap-2 text-[#1E3B23] font-bold text-lg">
            <Sprout className="h-6 w-6 text-[#2D5A34]" />
            <span>{t('appName')}</span>
          </Link>
          <LanguageToggle />
        </div>

        <h1 className="text-2xl font-bold text-[#1E3B23]">{t('auth.loginTitle')}</h1>

        {error && (
          <div className="mt-4 p-3 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              {t('auth.email')}
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-xl border border-[#D6D3C7] px-3.5 py-2.5 text-base focus:outline-none focus:ring-2 focus:ring-[#2D5A34]"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              {t('auth.password')}
            </label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-xl border border-[#D6D3C7] px-3.5 py-2.5 text-base focus:outline-none focus:ring-2 focus:ring-[#2D5A34]"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-3 rounded-xl bg-[#2D5A34] hover:bg-[#1E3B23] text-white font-semibold text-base min-h-[48px] disabled:opacity-60"
          >
            {submitting ? t('common.loading') : t('auth.signInBtn')}
          </button>
        </form>

        <p className="mt-5 text-sm text-center text-gray-600">
          {t('auth.noAccount')}{' '}
          <Link to="/register" className="text-[#2D5A34] font-semibold hover:underline">
            {t('nav.register')}
          </Link>
        </p>
      </div>
    </div>
  );
};
