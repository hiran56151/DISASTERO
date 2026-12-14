"use client";

import React, { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { CheckSquare, PhoneCall, Printer, Shield } from "lucide-react";
import { api } from "@/lib/api";
import { useAppPrefs } from "@/hooks/useAppPrefs";
import type { DisasterType } from "@/types/api";

interface ChecklistItem {
  id: string;
  task: string;
  source: string;
}

export default function PreparednessPage() {
  const { language } = useAppPrefs();
  const [locationId, setLocationId] = useState("IND-OD-PURI");
  const [disasterType, setDisasterType] = useState<DisasterType>("flood");
  const [profileType, setProfileType] = useState("household");
  const [scenarioLevel, setScenarioLevel] = useState("elevated");
  const [accessibilityNeeds, setAccessibilityNeeds] = useState<string[]>([]);
  const [checkedIds, setCheckedIds] = useState<string[]>([]);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem("dl_prep_checked");
      if (saved) setCheckedIds(JSON.parse(saved));
    } catch {
      // ignore
    }
  }, []);

  const toggleCheck = (id: string) => {
    setCheckedIds((prev) => {
      const next = prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id];
      try {
        window.localStorage.setItem("dl_prep_checked", JSON.stringify(next));
      } catch {
        // ignore
      }
      return next;
    });
  };

  const toggleAccessibility = (need: string) => {
    setAccessibilityNeeds((prev) => (prev.includes(need) ? prev.filter((x) => x !== need) : [...prev, need]));
  };

  const { data: locations = [] } = useQuery({
    queryKey: ["prep-locs"],
    queryFn: () => api.getLocations(),
  });

  const { data: plan } = useQuery({
    queryKey: ["prep-plan", locationId, disasterType, profileType, accessibilityNeeds.join(","), scenarioLevel, language],
    queryFn: () =>
      api.generatePreparedness({
        location_id: locationId,
        disaster_type: disasterType,
        profile_type: profileType,
        accessibility_needs: accessibilityNeeds,
        scenario_level: scenarioLevel,
        language,
      }),
  });

  const sections = (plan?.sections as Record<string, ChecklistItem[]> | undefined) || {
    before: [],
    during: [],
    after: [],
  };
  const allItems = [...(sections.before || []), ...(sections.during || []), ...(sections.after || [])];
  const completedCount = allItems.filter((item) => checkedIds.includes(item.id)).length;
  const readinessPct = allItems.length > 0 ? Math.round((completedCount / allItems.length) * 100) : 0;

  return (
    <div className="space-y-5">
      {/* Configuration */}
      <section className="surface-card p-4 sm:p-5 print:hidden">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label htmlFor="prep-loc" className="block text-xs font-semibold text-[var(--text-secondary)]">
              Location
            </label>
            <select
              id="prep-loc"
              value={locationId}
              onChange={(e) => setLocationId(e.target.value)}
              className="mt-1 min-h-[44px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              {locations.map((l) => (
                <option key={l.location_id} value={l.location_id}>
                  {l.location_name} ({l.state})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="prep-haz" className="block text-xs font-semibold text-[var(--text-secondary)]">
              Disaster Type
            </label>
            <select
              id="prep-haz"
              value={disasterType}
              onChange={(e) => setDisasterType(e.target.value as DisasterType)}
              className="mt-1 min-h-[44px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              <option value="flood">Flood</option>
              <option value="cyclone">Cyclone</option>
              <option value="extreme_rainfall">Extreme Rainfall</option>
              <option value="landslide">Landslide</option>
            </select>
          </div>

          <div>
            <label htmlFor="prep-profile" className="block text-xs font-semibold text-[var(--text-secondary)]">
              Household / Institution Mode
            </label>
            <select
              id="prep-profile"
              value={profileType}
              onChange={(e) => setProfileType(e.target.value)}
              className="mt-1 min-h-[44px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              <option value="household">Household / Family</option>
              <option value="school">School</option>
              <option value="college">College / Hostel</option>
              <option value="hospital">Hospital / Clinic</option>
              <option value="office">Office / Workplace</option>
              <option value="community">Community Organization / NGO</option>
            </select>
          </div>

          <div>
            <label htmlFor="prep-scen" className="block text-xs font-semibold text-[var(--text-secondary)]">
              Preparedness Scenario
            </label>
            <select
              id="prep-scen"
              value={scenarioLevel}
              onChange={(e) => setScenarioLevel(e.target.value)}
              className="mt-1 min-h-[44px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              <option value="routine">Routine Seasonal Readiness</option>
              <option value="elevated">Elevated Watch Readiness</option>
              <option value="severe">Severe Warning Preparation</option>
            </select>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <span className="font-semibold text-[var(--text-secondary)]">Accessibility Needs:</span>
            {[
              { id: "mobility", label: "Wheelchair / Mobility" },
              { id: "elderly", label: "Elderly / Chronic Medical" },
              { id: "sensory", label: "Hearing / Visual Support" },
            ].map((acc) => (
              <label key={acc.id} className="flex min-h-[34px] cursor-pointer items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={accessibilityNeeds.includes(acc.id)}
                  onChange={() => toggleAccessibility(acc.id)}
                  className="h-4 w-4"
                />
                <span>{acc.label}</span>
              </label>
            ))}
          </div>

          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg border border-[var(--border-strong)] px-3.5 text-xs font-semibold hover:bg-[var(--bg-subtle)]"
          >
            <Printer className="h-4 w-4" aria-hidden="true" />
            <span>Print / Save Checklist</span>
          </button>
        </div>
      </section>

      {/* Checklist Progress */}
      <section className="surface-card p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
              <Shield className="h-4 w-4 text-[#0F766E]" aria-hidden="true" />
              <span>Checklist-Based Readiness Score: {readinessPct}%</span>
            </h2>
            <p className="mt-0.5 text-xs text-[var(--text-secondary)]">
              {String(
                plan?.readiness_disclaimer ||
                  "Checklist progress reflects self-reported preparation only and is not a safety guarantee."
              )}
            </p>
          </div>
          <span className="font-mono-data text-xs font-bold text-[#0B4F8A]">
            {completedCount} / {allItems.length} completed
          </span>
        </div>
        <div className="mt-2.5 h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
          <div className="h-full bg-[#0F766E] transition-all" style={{ width: `${readinessPct}%` }} />
        </div>
      </section>

      {/* Phases */}
      <section className="grid gap-4 lg:grid-cols-3">
        {(["before", "during", "after"] as const).map((phase) => (
          <div key={phase} className="surface-card p-4">
            <h3 className="flex items-center gap-2 text-sm font-bold capitalize text-[var(--text-primary)]">
              <CheckSquare className="h-4 w-4 text-[#0B4F8A]" aria-hidden="true" />
              <span>{phase} Disaster</span>
            </h3>
            <div className="mt-3 space-y-2.5">
              {(sections[phase] || []).map((item) => {
                const done = checkedIds.includes(item.id);
                return (
                  <label
                    key={item.id}
                    className={`flex min-h-[44px] cursor-pointer items-start gap-2.5 rounded-lg border p-2.5 text-xs ${
                      done
                        ? "border-emerald-200 bg-emerald-50 text-emerald-950"
                        : "border-[var(--border-hairline)] bg-[var(--bg-surface)]"
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={done}
                      onChange={() => toggleCheck(item.id)}
                      className="mt-0.5 h-4 w-4 shrink-0"
                    />
                    <div>
                      <span className={done ? "line-through opacity-80" : ""}>{item.task}</span>
                      <span className="mt-1 block text-[10px] text-[var(--text-muted)]">Source: {item.source}</span>
                    </div>
                  </label>
                );
              })}
            </div>
          </div>
        ))}
      </section>

      {/* Supply Kit & Official Helplines */}
      <section className="grid gap-4 md:grid-cols-2">
        <div className="surface-card p-4">
          <h3 className="text-sm font-bold text-[var(--text-primary)]">72-Hour Emergency Supply Kit</h3>
          <ul className="mt-2.5 space-y-2 text-xs">
            {((plan?.supply_kit as Array<{ item: string; category: string }> | undefined) || []).map((kit) => (
              <li key={kit.item} className="flex items-center justify-between border-b border-[var(--border-hairline)] pb-1.5">
                <span>{kit.item}</span>
                <span className="rounded bg-[var(--bg-subtle)] px-2 py-0.5 text-[10px] font-semibold text-[var(--text-secondary)]">
                  {kit.category}
                </span>
              </li>
            ))}
          </ul>
        </div>

        <div className="surface-card p-4">
          <h3 className="flex items-center gap-2 text-sm font-bold text-red-800">
            <PhoneCall className="h-4 w-4" aria-hidden="true" />
            <span>Verified Official Emergency Contacts (India)</span>
          </h3>
          <ul className="mt-2.5 space-y-2 text-xs">
            {((plan?.emergency_contacts as Array<{ label: string; number: string }> | undefined) || []).map((c) => (
              <li key={c.label} className="flex items-center justify-between border-b border-[var(--border-hairline)] pb-1.5">
                <span>{c.label}</span>
                <a href={`tel:${c.number.split(" ")[0]}`} className="font-mono-data font-bold text-[#0B4F8A]">
                  {c.number}
                </a>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  );
}
