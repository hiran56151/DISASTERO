"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { TRANSLATIONS } from "@/lib/i18n/translations";
import type { LanguageCode } from "@/types/api";

interface NotificationPrefs {
  officialAlertsOptIn: boolean;
  savedLocationDigest: boolean;
  preparednessReminders: boolean;
  permissionState: string;
}

interface AppPrefsContextValue {
  theme: "light" | "dark";
  setTheme: (t: "light" | "dark") => void;
  toggleTheme: () => void;
  language: LanguageCode;
  setLanguage: (lang: LanguageCode) => void;
  t: (key: string) => string;
  savedLocationIds: string[];
  toggleSavedLocation: (id: string) => void;
  highContrast: boolean;
  setHighContrast: (v: boolean) => void;
  reducedMotion: boolean;
  setReducedMotion: (v: boolean) => void;
  largeText: boolean;
  setLargeText: (v: boolean) => void;
  isOnline: boolean;
  notifications: NotificationPrefs;
  updateNotificationPrefs: (next: Partial<NotificationPrefs>) => void;
}

const AppPrefsContext = createContext<AppPrefsContextValue | null>(null);

export function AppPrefsProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = useState<"light" | "dark">("light");
  const [language, setLanguageState] = useState<LanguageCode>("en");
  const [savedLocationIds, setSavedLocationIds] = useState<string[]>(["IND-OD-PURI", "IND-TN-CHEN"]);
  const [highContrast, setHighContrast] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(false);
  const [largeText, setLargeText] = useState(false);
  const [isOnline, setIsOnline] = useState(true);
  const [notifications, setNotifications] = useState<NotificationPrefs>({
    officialAlertsOptIn: false,
    savedLocationDigest: false,
    preparednessReminders: false,
    permissionState: "default",
  });

  useEffect(() => {
    try {
      const savedTheme = window.localStorage.getItem("dl_theme");
      if (savedTheme === "dark" || savedTheme === "light") setThemeState(savedTheme);
      const savedLang = window.localStorage.getItem("dl_lang") as LanguageCode | null;
      if (savedLang && savedLang in TRANSLATIONS) setLanguageState(savedLang);
      const savedLocs = window.localStorage.getItem("dl_saved_locs");
      if (savedLocs) setSavedLocationIds(JSON.parse(savedLocs));
      const savedNotif = window.localStorage.getItem("dl_notif_prefs");
      if (savedNotif) setNotifications((prev) => ({ ...prev, ...JSON.parse(savedNotif) }));
    } catch {
      // ignore localStorage read errors
    }

    setIsOnline(typeof navigator !== "undefined" ? navigator.onLine : true);
    const onOnline = () => setIsOnline(true);
    const onOffline = () => setIsOnline(false);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);

    if (typeof window !== "undefined" && "Notification" in window) {
      setNotifications((prev) => ({ ...prev, permissionState: Notification.permission }));
    }
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  useEffect(() => {
    const root = document.documentElement;
    if (theme === "dark") root.classList.add("dark");
    else root.classList.remove("dark");
    root.style.fontSize = largeText ? "17px" : "16px";
    try {
      window.localStorage.setItem("dl_theme", theme);
    } catch {
      // ignore
    }
  }, [theme, largeText]);

  const setTheme = (next: "light" | "dark") => setThemeState(next);
  const toggleTheme = () => setThemeState((prev) => (prev === "light" ? "dark" : "light"));

  const setLanguage = (lang: LanguageCode) => {
    setLanguageState(lang);
    try {
      window.localStorage.setItem("dl_lang", lang);
    } catch {
      // ignore
    }
  };

  const toggleSavedLocation = (id: string) => {
    setSavedLocationIds((prev) => {
      const next = prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id];
      try {
        window.localStorage.setItem("dl_saved_locs", JSON.stringify(next));
      } catch {
        // ignore
      }
      return next;
    });
  };

  const updateNotificationPrefs = (next: Partial<NotificationPrefs>) => {
    setNotifications((prev) => {
      const updated = { ...prev, ...next };
      try {
        window.localStorage.setItem("dl_notif_prefs", JSON.stringify(updated));
      } catch {
        // ignore
      }
      return updated;
    });
  };

  const t = (key: string) => TRANSLATIONS[language]?.[key] || TRANSLATIONS.en[key] || key;

  return (
    <AppPrefsContext.Provider
      value={{
        theme,
        setTheme,
        toggleTheme,
        language,
        setLanguage,
        t,
        savedLocationIds,
        toggleSavedLocation,
        highContrast,
        setHighContrast,
        reducedMotion,
        setReducedMotion,
        largeText,
        setLargeText,
        isOnline,
        notifications,
        updateNotificationPrefs,
      }}
    >
      {children}
    </AppPrefsContext.Provider>
  );
}

export function useAppPrefs() {
  const ctx = useContext(AppPrefsContext);
  if (!ctx) throw new Error("useAppPrefs must be used inside AppPrefsProvider");
  return ctx;
}
