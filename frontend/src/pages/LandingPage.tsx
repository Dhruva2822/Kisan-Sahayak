import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Sprout } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { useI18n } from '../hooks/useI18n';
import { LanguageToggle } from '../components/LanguageToggle';

export const LandingPage: React.FC = () => {
  const { token, user } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();

  const handleStart = () => {
    if (token && user) {
      navigate('/dashboard');
    } else {
      navigate('/login');
    }
  };

  return (
    <div className="min-h-screen relative flex flex-col justify-between bg-[#1B2A1E] text-white overflow-hidden">
      {/* Real Farmer Field Background Image */}
      <img
        src="/images/farmer-hero.jpg"
        alt="Indian farmer inspecting crop leaf in the field"
        className="absolute inset-0 w-full h-full object-cover object-center"
      />
      <div className="absolute inset-0 bg-[#142016]/65" />

      {/* Top Bar */}
      <header className="relative z-10 max-w-6xl w-full mx-auto px-5 py-5 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="h-10 w-10 rounded-xl bg-[#2D5A34] flex items-center justify-center border border-white/20">
            <Sprout className="h-5 w-5 text-[#E9EFE6]" />
          </div>
          <div>
            <div className="font-bold text-lg leading-tight">{t('appName')}</div>
            <div className="text-xs text-[#DCE5DA]">{t('tagline')}</div>
          </div>
        </div>

        <LanguageToggle />
      </header>

      {/* Welcome Invitation & Start CTA */}
      <main className="relative z-10 max-w-6xl w-full mx-auto px-5 py-12 flex-1 flex items-center">
        <div className="max-w-xl bg-[#162318]/85 border border-white/15 rounded-2xl p-7 md:p-10 space-y-6">
          <div className="inline-block px-3 py-1 rounded-full bg-[#2D5A34] text-[#E9EFE6] text-xs font-semibold">
            {t('landing.welcomeBadge')}
          </div>

          <h1 className="text-3xl md:text-4xl font-bold leading-tight text-white">
            {t('landing.heroTitle')}
          </h1>

          <p className="text-base text-[#E6ECE5] leading-relaxed">
            {t('landing.heroSubtitle')}
          </p>

          <div className="pt-2">
            <button
              type="button"
              onClick={handleStart}
              className="inline-flex items-center justify-center gap-3 px-8 py-4 rounded-xl bg-[#2D5A34] hover:bg-[#386E40] border border-[#E9EFE6]/30 text-white font-bold text-lg min-h-[54px] transition-colors shadow-md"
            >
              <span>{token ? t('landing.continueBtn') : t('landing.startBtn')}</span>
              <ArrowRight className="h-5 w-5" />
            </button>
          </div>
        </div>
      </main>

      <footer className="relative z-10 max-w-6xl w-full mx-auto px-5 py-4 text-xs text-[#C8D7C5]">
        {t('appName')} • English &amp; తెలుగు
      </footer>
    </div>
  );
};
