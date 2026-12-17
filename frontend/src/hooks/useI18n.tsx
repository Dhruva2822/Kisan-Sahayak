import React, { createContext, useContext, useEffect, useState } from 'react';
import en from '../locales/en.json';
import te from '../locales/te.json';

export type Language = 'en' | 'te';

type Translations = typeof en;

const dictionaries: Record<Language, Translations> = {
  en,
  te: te as Translations,
};

interface I18nContextValue {
  lang: Language;
  setLang: (lang: Language) => void;
  t: (key: string) => string;
}

const I18nContext = createContext<I18nContextValue | undefined>(undefined);

function lookup(obj: Record<string, unknown>, path: string): string | undefined {
  const parts = path.split('.');
  let current: unknown = obj;
  for (const part of parts) {
    if (current && typeof current === 'object' && part in current) {
      current = (current as Record<string, unknown>)[part];
    } else {
      return undefined;
    }
  }
  return typeof current === 'string' ? current : undefined;
}

export const I18nProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [lang, setLangState] = useState<Language>(() => {
    const saved = localStorage.getItem('agrisense_lang');
    return saved === 'te' ? 'te' : 'en';
  });

  useEffect(() => {
    localStorage.setItem('agrisense_lang', lang);
    document.documentElement.setAttribute('data-lang', lang);
    document.documentElement.lang = lang;
  }, [lang]);

  const setLang = (next: Language) => setLangState(next);

  const t = (key: string): string => {
    return lookup(dictionaries[lang] as unknown as Record<string, unknown>, key) ??
      lookup(dictionaries.en as unknown as Record<string, unknown>, key) ??
      key;
  };

  return (
    <I18nContext.Provider value={{ lang, setLang, t }}>
      {children}
    </I18nContext.Provider>
  );
};

export function useI18n(): I18nContextValue {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error('useI18n must be used within I18nProvider');
  return ctx;
}
