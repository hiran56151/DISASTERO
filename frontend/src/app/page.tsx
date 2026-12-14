"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Activity,
  ArrowRight,
  BarChart3,
  BookOpen,
  Database,
  MapPin,
  ShieldCheck,
  SlidersHorizontal,
} from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { DisasterType } from "@/types/api";

export default function LandingPage() {
  const router = useRouter();
  const [selectedLoc, setSelectedLoc] = useState("IND-OD-PURI");
  const [selectedHazard, setSelectedHazard] = useState<DisasterType>("flood");

  const { data: locations = [] } = useQuery({
    queryKey: ["locations-landing"],
    queryFn: () => api.getLocations(),
  });

  const { data: disasterTypes = [] } = useQuery({
    queryKey: ["disaster-types"],
    queryFn: () => api.getDisasterTypes(),
  });

  const handleLaunch = (e: React.FormEvent) => {
    e.preventDefault();
    router.push(`/assess?location=${encodeURIComponent(selectedLoc)}&hazard=${encodeURIComponent(selectedHazard)}`);
  };

  return (
    <div className="min-h-screen bg-[#F7F8FA] text-[#0F172A]">
      {/* Clean Civic Top Bar */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-2.5">
            <img
              src="/brand/disastero-mark.png"
              alt="DISASTERO emblem"
              className="h-10 w-10 rounded-lg border border-slate-200 bg-white object-contain p-0.5"
            />
            <div>
              <span className="block text-base font-bold tracking-tight">DISASTERO</span>
              <span className="block text-[11px] text-slate-500">
                Understand Risk. Prepare Smarter. Protect Lives.
              </span>
            </div>
          </div>
          <div className="flex items-center gap-2 sm:gap-3">
            <Link
              href="/alerts"
              className="hidden sm:inline-flex min-h-[40px] items-center rounded-lg border border-slate-200 px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Official Alerts
            </Link>
            <Link
              href="/dashboard"
              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg bg-[#0B4F8A] px-3.5 text-xs font-semibold text-white hover:bg-[#093E6D]"
            >
              <span>Open Dashboard</span>
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-10 px-4 py-8 sm:px-6 sm:py-12">
        {/* Hero + Interactive Quick Entry */}
        <section className="grid gap-6 lg:grid-cols-12 lg:items-center">
          <div className="space-y-4 lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-sky-200 bg-sky-50 px-3 py-1 text-xs font-semibold text-[#0B4F8A]">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Google Solution Challenge (GSC) Civic Platform · India & Global Ready</span>
            </div>
            <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl lg:text-[42px] lg:leading-[1.15]">
              Clear, explainable disaster risk intelligence for communities & institutions.
            </h1>
            <p className="max-w-2xl text-sm leading-relaxed text-slate-600 sm:text-base">
              DISASTERO combines verified historical records from IMD/NDMA, NASA POWER environmental
              observations, live Open-Meteo forecasts, and SHAP-explained machine learning models—while clearly
              separating historical patterns from live forecasts and official government warnings.
            </p>
            <div className="flex flex-wrap gap-3 pt-1">
              <Link
                href="/dashboard"
                className="inline-flex min-h-[44px] items-center gap-2 rounded-lg bg-[#0B4F8A] px-5 text-sm font-semibold text-white hover:bg-[#093E6D]"
              >
                <span>Open Intelligence Dashboard</span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                href="/preparedness"
                className="inline-flex min-h-[44px] items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 text-sm font-semibold text-slate-800 hover:bg-slate-50"
              >
                <BookOpen className="h-4 w-4 text-[#0F766E]" aria-hidden="true" />
                <span>Preparedness Planner</span>
              </Link>
            </div>
          </div>

          {/* Interactive Assessment Quick Launcher */}
          <div className="surface-card p-5 lg:col-span-5">
            <div className="mb-3 flex items-center justify-between gap-3 border-b border-slate-100 pb-3">
              <div>
                <h2 className="text-base font-bold text-slate-900">Quick Risk & Evidence Lookup</h2>
                <p className="mt-0.5 text-xs text-slate-600">
                  Inspect historical evidence, SHAP drivers & coverage.
                </p>
              </div>
              <img
                src="/brand/disastero-logo.png"
                alt="DISASTERO official logo"
                className="h-14 w-auto shrink-0 object-contain"
              />
            </div>
            <form onSubmit={handleLaunch} className="mt-4 space-y-3.5">
              <div>
                <label htmlFor="landing-location" className="block text-xs font-semibold text-slate-700">
                  Location / District
                </label>
                <select
                  id="landing-location"
                  value={selectedLoc}
                  onChange={(e) => setSelectedLoc(e.target.value)}
                  className="mt-1 w-full min-h-[44px] rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900"
                >
                  {locations.length > 0 ? (
                    locations.map((loc) => (
                      <option key={loc.location_id} value={loc.location_id}>
                        {loc.location_name} — {loc.state} {loc.is_synthetic ? "(Synthetic)" : ""}
                      </option>
                    ))
                  ) : (
                    <>
                      <option value="IND-OD-PURI">Puri — Odisha</option>
                      <option value="IND-TN-CHEN">Chennai — Tamil Nadu</option>
                      <option value="IND-KL-WAYA">Wayanad — Kerala</option>
                      <option value="IND-AS-BARP">Barpeta — Assam</option>
                    </>
                  )}
                </select>
              </div>

              <div>
                <label htmlFor="landing-hazard" className="block text-xs font-semibold text-slate-700">
                  Disaster Type
                </label>
                <select
                  id="landing-hazard"
                  value={selectedHazard}
                  onChange={(e) => setSelectedHazard(e.target.value as DisasterType)}
                  className="mt-1 w-full min-h-[44px] rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-900"
                >
                  <option value="flood">Riverine & Urban Flood (Validated Prototype)</option>
                  <option value="cyclone">Tropical Cyclone & Gale (Validated Prototype)</option>
                  <option value="extreme_rainfall">Extreme Rainfall (Experimental)</option>
                  <option value="heatwave">Heatwave (Experimental)</option>
                  <option value="landslide">Landslide (Experimental)</option>
                </select>
              </div>

              <button
                type="submit"
                className="flex min-h-[44px] w-full items-center justify-center gap-2 rounded-lg bg-[#0F766E] px-4 text-sm font-semibold text-white hover:bg-[#0B5D57]"
              >
                <Activity className="h-4 w-4" aria-hidden="true" />
                <span>Analyze Risk & Supporting Evidence</span>
              </button>
            </form>
          </div>
        </section>

        {/* Core Capabilities */}
        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            {
              icon: BarChart3,
              title: "Historical & ML Intelligence",
              desc: "Trains Logistic Regression, Random Forest, Gradient Boosting, and XGBoost on pre-event features with zero target leakage.",
              href: "/validation",
            },
            {
              icon: MapPin,
              title: "Geospatial Risk Mapping",
              desc: "Inspect coastal & basin stations across Odisha, AP, WB, TN, Kerala, Assam, and Maharashtra with tabular fallbacks.",
              href: "/map",
            },
            {
              icon: SlidersHorizontal,
              title: "What-If Scenario Simulator",
              desc: "Stress-test rainfall surges, wind speeds, river stage, and drainage conditions with automatic out-of-range warnings.",
              href: "/simulator",
            },
            {
              icon: Database,
              title: "Transparent Provenance",
              desc: "Every dataset record and backtest result separates verified historical facts from seeded synthetic demonstrations.",
              href: "/data-center",
            },
          ].map((card) => {
            const Icon = card.icon;
            return (
              <Link key={card.title} href={card.href} className="surface-card group p-4 hover:border-sky-300">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-sky-50 text-[#0B4F8A]">
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </div>
                <h3 className="mt-3 text-sm font-bold text-slate-900 group-hover:text-[#0B4F8A]">{card.title}</h3>
                <p className="mt-1 text-xs leading-relaxed text-slate-600">{card.desc}</p>
              </Link>
            );
          })}
        </section>

        {/* Supported Disaster Types */}
        <section className="surface-card p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-bold text-slate-900">Supported Hazards & Readiness Status</h2>
              <p className="text-xs text-slate-600">
                Hazard-specific weighting and validation thresholds; unvalidated hazards clearly disclose limitations.
              </p>
            </div>
            <Link href="/validation" className="text-xs font-semibold text-[#0B4F8A] hover:underline">
              Inspect Model Validation Center →
            </Link>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {disasterTypes.slice(0, 10).map((d) => (
              <div key={d.hazard_type} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <div className="flex items-center justify-between gap-1">
                  <span className="text-xs font-bold text-slate-900">{d.display_name}</span>
                </div>
                <span
                  className={`mt-1.5 inline-block rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ${
                    d.support_status === "validated_prototype"
                      ? "bg-emerald-100 text-emerald-800"
                      : d.support_status === "experimental"
                      ? "bg-amber-100 text-amber-800"
                      : "bg-slate-200 text-slate-700"
                  }`}
                >
                  {d.support_status.replace("_", " ")}
                </span>
                <p className="mt-1.5 text-[11px] leading-snug text-slate-600">{d.description}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Responsible AI & Safety Disclaimer */}
        <footer className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs leading-relaxed text-amber-950">
          <strong className="font-bold">Responsible AI & Safety Notice:</strong> DISASTERO provides historical
          risk analysis, scenario-based intelligence, and general preparedness guidance. It is not an official emergency
          authority or a guaranteed disaster prediction system. Always follow official directives from NDMA, IMD,
          State/District Disaster Management Authorities, and emergency services (112).
        </footer>
      </main>
    </div>
  );
}
