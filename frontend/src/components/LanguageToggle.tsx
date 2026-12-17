import React from 'react';
import { Languages } from 'lucide-react';
import { useI18n } from '../hooks/useI18n';

export const LanguageToggle: React.FC<{ className?: string }> = ({ className = '' }) => {
  const { lang, setLang } = useI18n();

  return (
    <button
      type="button"
      onClick={() => setLang(lang === 'en' ? 'te' : 'en')}
      className={`inline-flex items-center gap-2 rounded-lg border border-[#D6D3C7] bg-white px-3 py-1.5 text-xs font-semibold text-[#1E3B23] hover:bg-[#EBF2EA] transition-colors min-h-[36px] ${className}`}
      aria-label="Switch language between English and Telugu"
    >
      <Languages className="h-4 w-4 text-[#2D5A34]" />
      <span>{lang === 'en' ? 'తెలుగు' : 'English'}</span>
    </button>
  );
};
