"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Bell, Bookmark, Eye, Globe, Shield, Sun } from "lucide-react";
import { useAppPrefs } from "@/hooks/useAppPrefs";
import { LANGUAGE_LABELS } from "@/lib/i18n/translations";
import type { LanguageCode } from "@/types/api";
import { api } from "@/lib/api";

export default function SettingsPage() {
  const {
    theme,
    setTheme,
    language,
    setLanguage,
    savedLocationIds,
    toggleSavedLocation,
    largeText,
    setLargeText,
    reducedMotion,
    setReducedMotion,
    notifications,
    updateNotificationPrefs,
  } = useAppPrefs();

  const { data: locations = [] } = useQuery({
    queryKey: ["settings-locs"],
    queryFn: () => api.getLocations(),
  });

  const requestNotifPermission = async () => {
    if (typeof window === "undefined" || !("Notification" in window)) {
      updateNotificationPrefs({ permissionState: "unsupported" });
      return;
    }
    const perm = await Notification.requestPermission();
    updateNotificationPrefs({ permissionState: perm, officialAlertsOptIn: perm === "granted" });
  };

  const notifSupported = typeof window !== "undefined" && "Notification" in window;

  return (
    <div className="space-y-5">
      <section className="grid gap-4 md:grid-cols-2">
        <div className="surface-card space-y-3 p-4">
          <h2 className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
            <Globe className="h-4 w-4 text-[#0B4F8A]" />
            <span>Language & Appearance</span>
          </h2>
          <div>
            <label htmlFor="set-lang" className="block text-xs font-semibold text-[var(--text-secondary)]">
              Interface Language
            </label>
            <select
              id="set-lang"
              value={language}
              onChange={(e) => setLanguage(e.target.value as LanguageCode)}
              className="mt-1 min-h-[44px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              {Object.entries(LANGUAGE_LABELS).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </div>
          <div>
            <span className="block text-xs font-semibold text-[var(--text-secondary)]">Theme Mode</span>
            <div className="mt-1.5 flex gap-2">
              <button
                type="button"
                onClick={() => setTheme("light")}
                className={`flex min-h-[42px] flex-1 items-center justify-center gap-1.5 rounded-lg border text-xs font-semibold ${
                  theme === "light" ? "border-[#0B4F8A] bg-sky-50 text-[#0B4F8A]" : "border-[var(--border-strong)]"
                }`}
              >
                <Sun className="h-4 w-4" /> Clean Light (Default)
              </button>
              <button
                type="button"
                onClick={() => setTheme("dark")}
                className={`flex min-h-[42px] flex-1 items-center justify-center gap-1.5 rounded-lg border text-xs font-semibold ${
                  theme === "dark" ? "border-[#0B4F8A] bg-sky-50 text-[#0B4F8A]" : "border-[var(--border-strong)]"
                }`}
              >
                Dark Slate
              </button>
            </div>
          </div>
        </div>

        <div className="surface-card space-y-3 p-4">
          <h2 className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
            <Eye className="h-4 w-4 text-[#0B4F8A]" />
            <span>Accessibility Preferences</span>
          </h2>
          <label className="flex min-h-[42px] cursor-pointer items-center justify-between rounded-lg border border-[var(--border-hairline)] px-3 text-xs">
            <span>Larger Readable Typography</span>
            <input
              type="checkbox"
              checked={largeText}
              onChange={(e) => setLargeText(e.target.checked)}
              className="h-4 w-4"
            />
          </label>
          <label className="flex min-h-[42px] cursor-pointer items-center justify-between rounded-lg border border-[var(--border-hairline)] px-3 text-xs">
            <span>Prefer Reduced Motion</span>
            <input
              type="checkbox"
              checked={reducedMotion}
              onChange={(e) => setReducedMotion(e.target.checked)}
              className="h-4 w-4"
            />
          </label>
        </div>
      </section>

      {/* Saved Locations */}
      <section className="surface-card p-4">
        <h2 className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
          <Bookmark className="h-4 w-4 text-[#0B4F8A]" />
          <span>Saved Monitoring Locations ({savedLocationIds.length})</span>
        </h2>
        <p className="mt-1 text-xs text-[var(--text-secondary)]">
          Stored strictly locally in your browser without requiring GPS permission or personal accounts.
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          {locations.slice(0, 18).map((l) => {
            const active = savedLocationIds.includes(l.location_id);
            return (
              <button
                key={l.location_id}
                type="button"
                onClick={() => toggleSavedLocation(l.location_id)}
                className={`min-h-[38px] rounded-lg border px-3 text-xs font-medium ${
                  active
                    ? "border-[#0B4F8A] bg-sky-50 text-[#0B4F8A]"
                    : "border-[var(--border-hairline)] text-[var(--text-secondary)]"
                }`}
              >
                {active ? "✓ " : "+ "}
                {l.location_name}
              </button>
            );
          })}
        </div>
      </section>

      {/* Notifications & Privacy */}
      <section className="grid gap-4 md:grid-cols-2">
        <div className="surface-card space-y-2.5 p-4 text-xs">
          <h2 className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
            <Bell className="h-4 w-4 text-[#0B4F8A]" />
            <span>Notification Preferences</span>
          </h2>
          <p className="text-[var(--text-secondary)]">
            Browser Notification API status:{" "}
            <strong className="font-mono-data">{notifSupported ? notifications.permissionState : "not supported on this device"}</strong>.
            Notifications apply only to verified official alerts or user-set preparedness reminders—AI risk scores never
            send automated emergency alarms.
          </p>
          {notifSupported && (
            <button
              type="button"
              onClick={requestNotifPermission}
              className="inline-flex min-h-[40px] items-center rounded-lg border border-[var(--border-strong)] px-3 font-semibold hover:bg-[var(--bg-subtle)]"
            >
              Request Browser Notification Permission
            </button>
          )}
        </div>

        <div className="surface-card space-y-2 p-4 text-xs">
          <h2 className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
            <Shield className="h-4 w-4 text-[#0F766E]" />
            <span>Privacy & Data Handling</span>
          </h2>
          <p className="leading-relaxed text-[var(--text-secondary)]">
            DISASTERO minimizes personal data collection. Manual district selection requires zero GPS permissions.
            Saved locations and checklist progress stay on your local device. No user analytics are sold or shared with
            third parties.
          </p>
        </div>
      </section>
    </div>
  );
}
