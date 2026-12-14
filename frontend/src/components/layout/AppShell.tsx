"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bot,
  CheckSquare,
  ChevronLeft,
  ChevronRight,
  Compass,
  Database,
  Globe,
  Home,
  LayoutDashboard,
  Lock,
  Map as MapIcon,
  Menu,
  Moon,
  Settings,
  ShieldCheck,
  SlidersHorizontal,
  Sun,
  X,
} from "lucide-react";
import { useAppPrefs } from "@/hooks/useAppPrefs";
import { LANGUAGE_LABELS } from "@/lib/i18n/translations";
import type { LanguageCode } from "@/types/api";
import { ResponsibleAiBanner } from "@/components/common/ResponsibleAiBanner";

interface NavItem {
  href: string;
  key: string;
  icon: React.ComponentType<{ className?: string }>;
  group: "core" | "planning" | "governance";
}

const NAV_ITEMS: NavItem[] = [
  { href: "/dashboard", key: "nav_dashboard", icon: LayoutDashboard, group: "core" },
  { href: "/assess", key: "nav_assess", icon: Activity, group: "core" },
  { href: "/map", key: "nav_map", icon: MapIcon, group: "core" },
  { href: "/analytics", key: "nav_analytics", icon: BarChart3, group: "core" },
  { href: "/simulator", key: "nav_simulator", icon: SlidersHorizontal, group: "planning" },
  { href: "/preparedness", key: "nav_preparedness", icon: CheckSquare, group: "planning" },
  { href: "/assistant", key: "nav_assistant", icon: Bot, group: "planning" },
  { href: "/alerts", key: "nav_alerts", icon: AlertTriangle, group: "planning" },
  { href: "/validation", key: "nav_validation", icon: ShieldCheck, group: "governance" },
  { href: "/data-center", key: "nav_data", icon: Database, group: "governance" },
  { href: "/settings", key: "nav_settings", icon: Settings, group: "governance" },
  { href: "/admin", key: "nav_admin", icon: Lock, group: "governance" },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { theme, toggleTheme, language, setLanguage, t, isOnline } = useAppPrefs();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileMoreOpen, setMobileMoreOpen] = useState(false);

  // Public landing page uses a dedicated full-width editorial layout
  if (pathname === "/") {
    return (
      <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)]">
        {children}
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      {/* Desktop Collapsible Sidebar */}
      <aside
        aria-label="Primary Navigation"
        className={`hidden lg:flex lg:flex-col lg:sticky lg:top-0 lg:h-screen border-r border-[var(--border-hairline)] bg-[var(--bg-surface)] transition-all duration-200 ${
          collapsed ? "w-[74px]" : "w-[252px]"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-[var(--border-hairline)] px-4">
          <Link href="/" className="flex items-center gap-2.5 overflow-hidden">
            <img
              src="/brand/disastero-mark.png"
              alt="DISASTERO logo"
              className="h-9 w-9 shrink-0 rounded-lg border border-slate-200 bg-white object-contain p-0.5"
            />
            {!collapsed && (
              <div className="truncate">
                <span className="block text-sm font-bold tracking-tight text-[var(--text-primary)]">
                  DISASTERO
                </span>
                <span className="block text-[11px] text-[var(--text-muted)]">Civic Risk & Readiness</span>
              </div>
            )}
          </Link>
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="flex h-8 w-8 items-center justify-center rounded-md text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)]"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-2.5 py-3">
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                title={collapsed ? t(item.key) : undefined}
                className={`flex min-h-[42px] items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  active
                    ? "bg-sky-50 text-[#0B4F8A] border border-sky-200"
                    : "text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)] border border-transparent"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                {!collapsed && <span className="truncate">{t(item.key)}</span>}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-[var(--border-hairline)] p-3">
          {!collapsed ? (
            <div className="rounded-lg bg-[var(--bg-subtle)] p-2.5 text-[11px] text-[var(--text-secondary)]">
              <div className="flex items-center gap-1.5 font-semibold text-[var(--text-primary)]">
                <span
                  className={`h-2 w-2 rounded-full ${isOnline ? "bg-emerald-600" : "bg-amber-500"}`}
                  aria-hidden="true"
                />
                <span>{isOnline ? "Online Feeds Ready" : "Offline Guidance Mode"}</span>
              </div>
              <p className="mt-1 leading-relaxed">
                Emergency: <strong className="font-mono-data">112</strong> | Ambulance:{" "}
                <strong className="font-mono-data">108</strong>
              </p>
            </div>
          ) : (
            <div className="flex justify-center">
              <span
                title={isOnline ? "Online" : "Offline"}
                className={`h-2.5 w-2.5 rounded-full ${isOnline ? "bg-emerald-600" : "bg-amber-500"}`}
              />
            </div>
          )}
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Utility Header */}
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-2 border-b border-[var(--border-hairline)] bg-[var(--bg-surface)] px-3 sm:px-6">
          <div className="flex min-w-0 items-center gap-2">
            <Link
              href="/"
              className="flex lg:hidden h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-slate-200 bg-white p-0.5"
              aria-label="DISASTERO Home"
            >
              <img src="/brand/disastero-mark.png" alt="DISASTERO" className="h-8 w-8 object-contain" />
            </Link>
            <div className="min-w-0">
              <h1 className="truncate text-sm font-semibold sm:text-base text-[var(--text-primary)]">
                {t(NAV_ITEMS.find((n) => pathname.startsWith(n.href))?.key || "brand")}
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-1.5 sm:gap-2">
            <label htmlFor="header-lang-select" className="sr-only">
              Select language
            </label>
            <div className="flex items-center gap-1 rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-surface)] px-2 min-h-[38px]">
              <Globe className="h-3.5 w-3.5 text-[var(--text-muted)]" aria-hidden="true" />
              <select
                id="header-lang-select"
                value={language}
                onChange={(e) => setLanguage(e.target.value as LanguageCode)}
                className="bg-transparent text-xs font-medium text-[var(--text-primary)] focus:outline-none"
              >
                {Object.entries(LANGUAGE_LABELS).map(([code, label]) => (
                  <option key={code} value={code} className="bg-white text-slate-900">
                    {label}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="button"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === "light" ? "dark" : "light"} theme`}
              className="flex min-h-[38px] min-w-[38px] items-center justify-center rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-surface)] text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)]"
            >
              {theme === "light" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>

            <Link
              href="/offline"
              className="hidden sm:inline-flex min-h-[38px] items-center rounded-lg border border-[var(--border-hairline)] px-2.5 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)]"
            >
              Offline Kit
            </Link>
          </div>
        </header>

        {/* Page Body */}
        <main className="mx-auto w-full max-w-7xl flex-1 px-3 py-4 pb-24 sm:px-6 sm:py-6 lg:pb-8">
          <ResponsibleAiBanner />
          {children}
        </main>
      </div>

      {/* Mobile Bottom Navigation Bar */}
      <nav
        aria-label="Mobile Navigation"
        className="fixed bottom-0 left-0 right-0 z-40 flex items-center justify-around border-t border-[var(--border-hairline)] bg-[var(--bg-surface)] px-1 py-1 lg:hidden"
        style={{ paddingBottom: "max(0.25rem, env(safe-area-inset-bottom))" }}
      >
        {[
          { href: "/dashboard", label: t("nav_home"), icon: Home },
          { href: "/map", label: "Map", icon: MapIcon },
          { href: "/assess", label: "Assess", icon: Activity },
          { href: "/alerts", label: "Alerts", icon: AlertTriangle },
        ].map((item) => {
          const active = pathname === item.href;
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex min-h-[44px] min-w-[56px] flex-col items-center justify-center rounded-lg px-2 py-1 text-[11px] font-medium ${
                active ? "text-[#0B4F8A] bg-sky-50" : "text-[var(--text-secondary)]"
              }`}
            >
              <Icon className="h-4 w-4 mb-0.5" aria-hidden="true" />
              <span>{item.label}</span>
            </Link>
          );
        })}

        <button
          type="button"
          onClick={() => setMobileMoreOpen(true)}
          aria-label="Open more navigation pages"
          aria-expanded={mobileMoreOpen}
          className="flex min-h-[44px] min-w-[56px] flex-col items-center justify-center rounded-lg px-2 py-1 text-[11px] font-medium text-[var(--text-secondary)]"
        >
          <Menu className="h-4 w-4 mb-0.5" aria-hidden="true" />
          <span>{t("nav_more")}</span>
        </button>
      </nav>

      {/* Mobile Navigation Drawer */}
      {mobileMoreOpen && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="More pages">
          <div
            className="fixed inset-0 bg-slate-900/40"
            onClick={() => setMobileMoreOpen(false)}
          />
          <div className="fixed bottom-0 left-0 right-0 max-h-[82vh] overflow-y-auto rounded-t-2xl border-t border-[var(--border-hairline)] bg-[var(--bg-surface)] p-4 shadow-xl">
            <div className="mb-3 flex items-center justify-between">
              <span className="text-sm font-bold text-[var(--text-primary)]">All Platform Views</span>
              <button
                type="button"
                onClick={() => setMobileMoreOpen(false)}
                aria-label="Close navigation drawer"
                className="flex h-11 w-11 items-center justify-center rounded-lg border border-[var(--border-hairline)]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = pathname === item.href;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileMoreOpen(false)}
                    className={`flex min-h-[46px] items-center gap-2.5 rounded-lg border px-3 py-2 text-xs font-medium ${
                      active
                        ? "border-sky-300 bg-sky-50 text-[#0B4F8A]"
                        : "border-[var(--border-hairline)] bg-[var(--bg-surface)] text-[var(--text-primary)]"
                    }`}
                  >
                    <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                    <span className="truncate">{t(item.key)}</span>
                  </Link>
                );
              })}
              <Link
                href="/offline"
                onClick={() => setMobileMoreOpen(false)}
                className="flex min-h-[46px] items-center gap-2.5 rounded-lg border border-[var(--border-hairline)] px-3 py-2 text-xs font-medium"
              >
                <Compass className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>Offline Guidance</span>
              </Link>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
