"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Download, GitCompare, Search } from "lucide-react";
import { api } from "@/lib/api";
import type { DisasterType } from "@/types/api";
import { ExplanationPanel } from "@/features/risk/ExplanationPanel";
import { RiskBadge } from "@/components/common/RiskBadge";

function AssessContent() {
  const params = useSearchParams();
  const [searchQuery, setSearchQuery] = useState("");
  const [locationId, setLocationId] = useState(params.get("location") || "IND-OD-PURI");
  const [disasterType, setDisasterType] = useState<DisasterType>(
    (params.get("hazard") as DisasterType) || "flood"
  );
  const [period, setPeriod] = useState("");
  const [compareIds, setCompareIds] = useState<string[]>(["IND-OD-PURI", "IND-TN-CHEN", "IND-AS-BARP"]);
  const [pdfBusy, setPdfBusy] = useState(false);

  useEffect(() => {
    const loc = params.get("location");
    const haz = params.get("hazard") as DisasterType | null;
    if (loc) setLocationId(loc);
    if (haz) setDisasterType(haz);
  }, [params]);

  const { data: searchResults = [] } = useQuery({
    queryKey: ["loc-search", searchQuery],
    queryFn: () => api.searchLocations(searchQuery),
  });

  const { data: assessment, isLoading } = useQuery({
    queryKey: ["assess", locationId, disasterType, period],
    queryFn: () =>
      api.assessRisk({
        location_id: locationId,
        disaster_type: disasterType,
        analysis_period: period || null,
      }),
  });

  const { data: similarData } = useQuery({
    queryKey: ["similar", locationId, disasterType],
    queryFn: () => api.getSimilarEvents(locationId, disasterType),
  });

  const { data: compareData } = useQuery({
    queryKey: ["compare", compareIds, disasterType],
    queryFn: () => api.compareLocations({ location_ids: compareIds, disaster_type: disasterType }),
    enabled: compareIds.length >= 2,
  });

  const toggleCompare = (id: string) => {
    setCompareIds((prev) =>
      prev.includes(id)
        ? prev.length > 2
          ? prev.filter((x) => x !== id)
          : prev
        : prev.length < 5
        ? [...prev, id]
        : prev
    );
  };

  return (
    <div className="space-y-6">
      {/* Search + Assessment Form */}
      <section className="surface-card p-4 sm:p-5">
        <div className="grid gap-4 md:grid-cols-4">
          <div className="md:col-span-2">
            <label htmlFor="assess-search" className="block text-xs font-semibold text-[var(--text-secondary)]">
              Search & Select Location (try &quot;Odisha&quot;, &quot;Wayanad&quot;, or &quot;Sparse&quot;)
            </label>
            <div className="relative mt-1">
              <Search className="pointer-events-none absolute left-3 top-3.5 h-4 w-4 text-slate-400" />
              <input
                id="assess-search"
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Filter districts or states..."
                className="min-h-[44px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] pl-9 pr-3 text-sm"
              />
            </div>
            <select
              aria-label="Matched locations"
              value={locationId}
              onChange={(e) => setLocationId(e.target.value)}
              className="mt-2 min-h-[44px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              {searchResults.map((l) => (
                <option key={l.location_id} value={l.location_id}>
                  {l.location_name} — {l.state} {l.is_synthetic ? "(Synthetic)" : ""}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="assess-hazard" className="block text-xs font-semibold text-[var(--text-secondary)]">
              Disaster Type
            </label>
            <select
              id="assess-hazard"
              value={disasterType}
              onChange={(e) => setDisasterType(e.target.value as DisasterType)}
              className="mt-1 min-h-[44px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              <option value="flood">Flood (Validated Prototype)</option>
              <option value="cyclone">Cyclone (Validated Prototype)</option>
              <option value="extreme_rainfall">Extreme Rainfall (Experimental)</option>
              <option value="heatwave">Heatwave (Experimental)</option>
              <option value="landslide">Landslide (Experimental)</option>
              <option value="drought">Drought (Unavailable)</option>
            </select>
          </div>

          <div>
            <label htmlFor="assess-period" className="block text-xs font-semibold text-[var(--text-secondary)]">
              Analysis Period
            </label>
            <select
              id="assess-period"
              value={period}
              onChange={(e) => setPeriod(e.target.value)}
              className="mt-1 min-h-[44px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              <option value="">Latest Available Observation</option>
              <option value="2024">2024</option>
              <option value="2023">2023</option>
              <option value="2022">2022</option>
              <option value="2020">2020</option>
              <option value="2019">2019</option>
            </select>
            <button
              type="button"
              disabled={pdfBusy}
              onClick={async () => {
                setPdfBusy(true);
                try {
                  await api.downloadPdfReport({ location_id: locationId, disaster_type: disasterType });
                } finally {
                  setPdfBusy(false);
                }
              }}
              className="mt-2 flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-lg bg-[#0B4F8A] px-3 text-xs font-semibold text-white hover:bg-[#093E6D]"
            >
              <Download className="h-4 w-4" aria-hidden="true" />
              <span>{pdfBusy ? "Generating..." : "Download PDF Report"}</span>
            </button>
          </div>
        </div>
      </section>

      {isLoading ? (
        <div className="surface-card p-6 text-sm text-[var(--text-secondary)]">Running assessment...</div>
      ) : (
        assessment && <ExplanationPanel assessment={assessment} />
      )}

      {/* Historical Disaster Similarity Search */}
      {similarData && similarData.similar_events.length > 0 && (
        <section className="surface-card p-4 sm:p-5">
          <h3 className="text-sm font-bold text-[var(--text-primary)]">
            Historical Disaster Similarity Search
          </h3>
          <p className="mt-0.5 text-xs text-[var(--text-secondary)]">
            Past disasters with the closest environmental & coastal proximity profile to {similarData.location_name}.
          </p>
          <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {similarData.similar_events.map((m) => (
              <div
                key={String(m.event_id)}
                className="rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-subtle)] p-3 text-xs"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-[var(--text-primary)]">{String(m.location_name)}</span>
                  <span className="font-mono-data rounded bg-sky-100 px-2 py-0.5 font-semibold text-[#0B4F8A]">
                    {Math.round(Number(m.similarity_score) * 100)}% match
                  </span>
                </div>
                <p className="mt-1 text-[var(--text-secondary)]">
                  {String(m.event_date)} · {String(m.event_type)} ({String(m.severity)})
                </p>
                <p className="mt-1 text-[11px] text-[var(--text-muted)]">
                  Matched dimensions: {(m.matching_features as string[]).join(", ") || "Multi-feature vector"}
                </p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Multi-Location Comparison */}
      <section className="surface-card p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
              <GitCompare className="h-4 w-4 text-[#0B4F8A]" aria-hidden="true" />
              <span>Multi-Location Risk & Coverage Comparison</span>
            </h3>
            <p className="text-xs text-[var(--text-secondary)]">
              Toggle up to 5 locations below to compare historical hazard patterns and exposure.
            </p>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap gap-1.5">
          {searchResults.slice(0, 12).map((l) => {
            const selected = compareIds.includes(l.location_id);
            return (
              <button
                key={l.location_id}
                type="button"
                onClick={() => toggleCompare(l.location_id)}
                className={`min-h-[36px] rounded-full border px-3 text-xs font-medium transition-colors ${
                  selected
                    ? "border-[#0B4F8A] bg-sky-50 text-[#0B4F8A]"
                    : "border-[var(--border-hairline)] bg-[var(--bg-surface)] text-[var(--text-secondary)]"
                }`}
              >
                {l.location_name}
              </button>
            );
          })}
        </div>

        {compareData && (
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {compareData.comparisons.map((c) => (
              <div key={c.location.location_id} className="rounded-lg border border-[var(--border-hairline)] p-3 text-xs">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="font-bold text-[var(--text-primary)]">{c.location.location_name}</div>
                    <div className="text-[var(--text-muted)]">{c.location.state}</div>
                  </div>
                  <RiskBadge category={c.risk_category} score={c.risk_index} compact />
                </div>
                <dl className="mt-2.5 space-y-1">
                  <div className="flex justify-between">
                    <dt className="text-[var(--text-secondary)]">Coverage</dt>
                    <dd className="font-mono-data">{Math.round(c.data_coverage.coverage_score * 100)}%</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[var(--text-secondary)]">Historical Events</dt>
                    <dd className="font-mono-data">{c.data_coverage.historical_sample_size}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[var(--text-secondary)]">Vulnerability</dt>
                    <dd className="font-mono-data">{c.sub_scores?.vulnerability_score ?? "N/A"}</dd>
                  </div>
                </dl>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

export default function AssessPage() {
  return (
    <Suspense fallback={<div className="surface-card p-6 text-sm">Loading assessment tool...</div>}>
      <AssessContent />
    </Suspense>
  );
}
