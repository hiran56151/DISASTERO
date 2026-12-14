"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Download, Filter } from "lucide-react";
import { API_BASE, api } from "@/lib/api";
import { ProvenanceBadge, RiskBadge } from "@/components/common/RiskBadge";
import type { RiskCategory } from "@/types/api";

export default function AnalyticsPage() {
  const [disasterType, setDisasterType] = useState("");
  const [stateFilter, setStateFilter] = useState("");
  const [includeSynthetic, setIncludeSynthetic] = useState(true);

  const { data: trends } = useQuery({
    queryKey: ["hist-trends", disasterType, includeSynthetic],
    queryFn: () =>
      api.getHistoryTrends({
        disaster_type: disasterType || undefined,
        include_synthetic: includeSynthetic,
      }),
  });

  const { data: eventsData, isLoading } = useQuery({
    queryKey: ["hist-events", disasterType, stateFilter, includeSynthetic],
    queryFn: () =>
      api.getHistoryEvents({
        disaster_type: disasterType || undefined,
        state: stateFilter || undefined,
        include_synthetic: includeSynthetic,
        limit: 80,
      }),
  });

  const yearlyData = (trends?.yearly_counts as Array<Record<string, unknown>> | undefined) || [];
  const monthlyData = (trends?.monthly_distribution as Array<Record<string, unknown>> | undefined) || [];
  const topLocations = (trends?.top_locations as Array<Record<string, unknown>> | undefined) || [];
  const events = eventsData?.events || [];

  const csvDownloadUrl = `${API_BASE}/api/v1/history/events?format=csv&include_synthetic=${includeSynthetic}${
    disasterType ? `&disaster_type=${encodeURIComponent(disasterType)}` : ""
  }${stateFilter ? `&state=${encodeURIComponent(stateFilter)}` : ""}`;

  const toCategory = (sev: string): RiskCategory => {
    const map: Record<string, RiskCategory> = {
      low: "Low",
      moderate: "Moderate",
      high: "High",
      critical: "Critical",
    };
    return map[sev.toLowerCase()] || "Unknown";
  };

  return (
    <div className="space-y-5">
      {/* Filter Header */}
      <section className="surface-card p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <Filter className="h-4 w-4 text-[#0B4F8A]" aria-hidden="true" />
            <select
              aria-label="Filter disaster type"
              value={disasterType}
              onChange={(e) => setDisasterType(e.target.value)}
              className="min-h-[42px] rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              <option value="">All Hazards</option>
              <option value="flood">Flood</option>
              <option value="cyclone">Cyclone</option>
              <option value="extreme_rainfall">Extreme Rainfall</option>
              <option value="heatwave">Heatwave</option>
              <option value="landslide">Landslide</option>
            </select>

            <select
              aria-label="Filter state"
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              className="min-h-[42px] rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              <option value="">All States</option>
              {["Odisha", "Andhra Pradesh", "West Bengal", "Tamil Nadu", "Kerala", "Assam", "Maharashtra"].map(
                (st) => (
                  <option key={st} value={st}>
                    {st}
                  </option>
                )
              )}
            </select>

            <label className="flex min-h-[42px] cursor-pointer items-center gap-2 text-xs font-medium">
              <input
                type="checkbox"
                checked={includeSynthetic}
                onChange={(e) => setIncludeSynthetic(e.target.checked)}
                className="h-4 w-4"
              />
              <span>Include synthetic events</span>
            </label>
          </div>

          <a
            href={csvDownloadUrl}
            className="inline-flex min-h-[42px] items-center gap-1.5 rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3.5 text-xs font-semibold hover:bg-[var(--bg-subtle)]"
          >
            <Download className="h-4 w-4" aria-hidden="true" />
            <span>Export CSV</span>
          </a>
        </div>
        {Boolean(trends?.trend_note) && (
          <p className="mt-2.5 rounded-lg bg-slate-50 p-2.5 text-xs text-slate-700">
            <strong>Descriptive Trend Note:</strong> {String(trends?.trend_note)}
          </p>
        )}
      </section>

      {/* Charts */}
      <section className="grid gap-4 lg:grid-cols-2">
        <div className="surface-card p-4">
          <h2 className="text-sm font-bold text-[var(--text-primary)]">
            Disaster Frequency Over Time (Verified Real vs Synthetic)
          </h2>
          <div className="mt-3 h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={yearlyData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="year" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="real" stackId="a" name="Verified Real" fill="#0F766E" />
                <Bar dataKey="synthetic" stackId="a" name="Synthetic (Seed 42)" fill="#6366F1" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="surface-card p-4">
          <h2 className="text-sm font-bold text-[var(--text-primary)]">Monthly & Monsoon Seasonality</h2>
          <div className="mt-3 h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthlyData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" name="Events" fill="#0B4F8A" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      {/* Top Districts */}
      <section className="surface-card p-4">
        <h2 className="text-sm font-bold text-[var(--text-primary)]">Most Frequently Impacted Locations</h2>
        <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {topLocations.slice(0, 5).map((loc) => (
            <div key={String(loc.location_id)} className="rounded-lg border border-[var(--border-hairline)] p-3 text-xs">
              <div className="font-bold text-[var(--text-primary)]">{String(loc.location_name)}</div>
              <div className="text-[var(--text-muted)]">{String(loc.state)}</div>
              <div className="font-mono-data mt-2 text-lg font-bold text-[#0B4F8A]">
                {String(loc.event_count)} events
              </div>
              <div className="text-[11px] text-[var(--text-secondary)]">
                {String(loc.real_count)} real · {String(loc.synthetic_count)} synthetic · avg sev {String(loc.avg_severity)}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Event Timeline */}
      <section className="surface-card p-4">
        <h2 className="text-sm font-bold text-[var(--text-primary)]">
          Historical Event Timeline ({eventsData?.total ?? 0} matching records)
        </h2>
        {isLoading ? (
          <p className="mt-3 text-xs text-[var(--text-secondary)]">Loading historical events...</p>
        ) : (
          <div className="mt-3 grid gap-2.5 md:grid-cols-2">
            {events.map((ev) => (
              <div key={ev.event_id} className="rounded-lg border border-[var(--border-hairline)] p-3 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono-data font-bold text-[var(--text-primary)]">{ev.event_date}</span>
                  <div className="flex items-center gap-1.5">
                    <ProvenanceBadge isSynthetic={ev.is_synthetic} />
                    <RiskBadge category={toCategory(ev.severity)} score={ev.severity_score} compact />
                  </div>
                </div>
                <div className="mt-1 font-semibold text-[var(--text-primary)]">
                  {ev.location_name} ({ev.state}) — {ev.event_type.replace("_", " ").toUpperCase()}
                </div>
                <div className="mt-1 text-[11px] text-[var(--text-secondary)]">
                  Duration: {ev.duration_days}d · Source: {ev.source}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
