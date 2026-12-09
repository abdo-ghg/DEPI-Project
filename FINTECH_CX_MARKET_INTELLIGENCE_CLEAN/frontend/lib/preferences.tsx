"use client";

import { createContext, useContext, useEffect, useState } from "react";

export type Lang = "ar" | "en";
export type ThemeMode = "light" | "dark";

type PrefsContextValue = {
  lang: Lang;
  setLang: (l: Lang) => void;
  toggleLang: () => void;
  theme: ThemeMode;
  setTheme: (t: ThemeMode) => void;
  toggleTheme: () => void;
};

const PrefsContext = createContext<PrefsContextValue>({
  lang: "ar",
  setLang: () => {},
  toggleLang: () => {},
  theme: "light",
  setTheme: () => {},
  toggleTheme: () => {},
});

export function PreferencesProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("ar");
  const [theme, setThemeState] = useState<ThemeMode>("light");

  useEffect(() => {
    try {
      const savedLang = window.localStorage.getItem("sanad.lang");
      const savedTheme = window.localStorage.getItem("sanad.theme");
      if (savedLang === "ar" || savedLang === "en") setLangState(savedLang);
      if (savedTheme === "light" || savedTheme === "dark") setThemeState(savedTheme);
    } catch {
      /* ignore storage errors */
    }
  }, []);

  useEffect(() => {
    const html = document.documentElement;
    html.lang = lang;
    html.dir = lang === "ar" ? "rtl" : "ltr";
    html.classList.toggle("dark", theme === "dark");
    try {
      window.localStorage.setItem("sanad.lang", lang);
      window.localStorage.setItem("sanad.theme", theme);
    } catch {
      /* ignore */
    }
  }, [lang, theme]);

  const setLang = (l: Lang) => setLangState(l);
  const setTheme = (t: ThemeMode) => setThemeState(t);
  const toggleLang = () => setLangState((prev) => (prev === "ar" ? "en" : "ar"));
  const toggleTheme = () => setThemeState((prev) => (prev === "light" ? "dark" : "light"));

  return (
    <PrefsContext.Provider value={{ lang, setLang, toggleLang, theme, setTheme, toggleTheme }}>
      {children}
    </PrefsContext.Provider>
  );
}

export function usePreferences() {
  return useContext(PrefsContext);
}
