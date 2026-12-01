import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react"

import { LANGS, translations, type Lang, type TranslationKey } from "./translations"

type I18nContextValue = {
  lang: Lang
  setLang: (lang: Lang) => void
  t: (key: TranslationKey) => string
}

const I18nContext = createContext<I18nContextValue | null>(null)
const STORAGE_KEY = "novapve.lang"
const LEGACY_STORAGE_KEY = "novapanel.lang"

function isLang(v: string | null): v is Lang {
  return !!v && (LANGS as readonly string[]).includes(v)
}

function detectLang(): Lang {
  const saved = localStorage.getItem(STORAGE_KEY) ?? localStorage.getItem(LEGACY_STORAGE_KEY)
  if (isLang(saved)) return saved
  const nav = navigator.language.toLowerCase().slice(0, 2)
  return isLang(nav) ? nav : "en"
}

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(detectLang)

  useEffect(() => {
    document.documentElement.lang = lang
  }, [lang])

  const setLang = useCallback((next: Lang) => {
    localStorage.setItem(STORAGE_KEY, next)
    setLangState(next)
  }, [])

  const t = useCallback((key: TranslationKey) => translations[lang][key] ?? key, [lang])

  const value = useMemo(() => ({ lang, setLang, t }), [lang, setLang, t])
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useI18n() {
  const ctx = useContext(I18nContext)
  if (!ctx) throw new Error("useI18n must be used inside <I18nProvider>")
  return ctx
}
