"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Box, Maximize2, Minimize2, Search } from "lucide-react";
import { api } from "@/lib/api";
import type { DisasterType } from "@/types/api";
import { InteractiveRiskMap } from "@/features/map/InteractiveRiskMap";
import { ProvenanceBadge, RiskBadge } from "@/components/common/RiskBadge";

export default function MapPage() {
  const [disasterType, setDisasterType] = useState<DisasterType>("flood");
  const [stateFilter, setStateFilter] = useState("");
  const [searchTerm, setSearchTerm] = useState("");
  const [showSynthetic, setShowSynthetic] = useState(true);
  const [selectedId, setSelectedId] = useState("IND-OD-PURI");
  const [fullscreen, setFullscreen] = useState(false);
  const [mode3d, setMode3d] = useState(true);

  const { data: locations = [] } = useQuery({
    queryKey: ["map-locations"],
    queryFn: () => api.getLocations(),
  });

  const filteredLocations = useMemo(() => {
    return locations.filter((l) => {
      if (!showSynthetic && l.is_synthetic) return false;
      if (stateFilter && l.state !== stateFilter) return false;
      if (
        searchTerm &&
        !`${l.location_name} ${l.district} ${l.state}`.toLowerCase().includes(searchTerm.toLowerCase())
      ) {
        return false;
      }
      return true;
    });
  }, [locations, showSynthetic, stateFilter, searchTerm]);

  const { data: batchAssess } = useQuery({
    queryKey: ["map-batch", disasterType, filteredLocations.map((l) => l.location_id).join(",")],
    queryFn: async () => {
      if (filteredLocations.length === 0) return [];
      const results = await Promise.all(
        filteredLocations.slice(0, 27).map((l) =>
          api.assessRisk({ location_id: l.location_id, disaster_type: disasterType })
        )
      );
      return results;
    },
    enabled: filteredLocations.length > 0,
  });

  const points = useMemo(() => {
    const mapByLoc = new Map((batchAssess || []).map((a) => [a.location.location_id, a]));
    return filteredLocations.map((loc) => {
      const a = mapByLoc.get(loc.location_id);
      return {
        location: loc,
        risk_index: a?.risk_index ?? null,
        risk_category: a?.risk_category ?? "Unknown",
        assessment: a,
      };
    });
  }, [filteredLocations, batchAssess]);

  const selectedPoint = points.find((p) => p.location.location_id === selectedId) || points[0];
  const states = Array.from(new Set(locations.map((l) => l.state))).sort();

  return (
    <div className="space-y-4">
      {/* Controls */}
      <section className="surface-card p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-1 flex-wrap items-center gap-2.5">
            <div className="relative min-w-[200px] flex-1">
              <Search className="pointer-events-none absolute left-3 top-3.5 h-4 w-4 text-slate-400" />
              <input
                type="text"
                aria-label="Search map locations"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search coastal or basin station..."
                className="min-h-[44px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] pl-9 pr-3 text-sm"
              />
            </div>

            <select
              aria-label="Filter by state"
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              className="min-h-[44px] rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              <option value="">All States</option>
              {states.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>

            <select
              aria-label="Hazard layer"
              value={disasterType}
              onChange={(e) => setDisasterType(e.target.value as DisasterType)}
              className="min-h-[44px] rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              <option value="flood">Flood Risk Layer</option>
              <option value="cyclone">Cyclone Risk Layer</option>
              <option value="extreme_rainfall">Extreme Rainfall (Exp.)</option>
              <option value="heatwave">Heatwave (Exp.)</option>
              <option value="landslide">Landslide (Exp.)</option>
            </select>

            <label className="flex min-h-[44px] cursor-pointer items-center gap-2 text-xs font-medium">
              <input
                type="checkbox"
                checked={showSynthetic}
                onChange={(e) => setShowSynthetic(e.target.checked)}
                className="h-4 w-4"
              />
              <span>Synthetic stations</span>
            </label>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setMode3d((v) => !v)}
              className={`inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border px-3 text-xs font-semibold ${
                mode3d ? "border-[#0B4F8A] bg-sky-50 text-[#0B4F8A]" : "border-[var(--border-strong)]"
              }`}
            >
              <Box className="h-4 w-4" />
              <span>{mode3d ? "3D Columns On" : "2D Plan"}</span>
            </button>
            <button
              type="button"
              onClick={() => setFullscreen((f) => !f)}
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border border-[var(--border-strong)] px-3 text-xs font-semibold hover:bg-[var(--bg-subtle)]"
            >
              {fullscreen ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
              <span>{fullscreen ? "Exit Fullscreen" : "Expand Map"}</span>
            </button>
          </div>
        </div>

        {/* Legend */}
        <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-[var(--text-secondary)]">
          <span className="font-semibold text-[var(--text-primary)]">Legend:</span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-3 w-3 rounded-full bg-[#15803D]" /> Low (0–29)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-3 w-3 rounded-full bg-[#B45309]" /> Moderate (30–59)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-3 w-3 rounded-full bg-[#C2410C]" /> High (60–79)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-3 w-3 rounded-full bg-[#B91C1C]" /> Critical (80–100)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-3 w-3 rounded-full bg-[#64748B]" /> Unknown / Insufficient Data
          </span>
        </div>
      </section>

      <div className={`grid gap-4 ${fullscreen ? "grid-cols-1" : "lg:grid-cols-12"}`}>
        <div className={fullscreen ? "col-span-1" : "lg:col-span-8"}>
          <InteractiveRiskMap
            points={points}
            selectedId={selectedId}
            onSelect={(id) => setSelectedId(id)}
            mode3d={mode3d}
          />
        </div>

        {/* Selected Station Inspector + Accessible Location List */}
        <div className={`${fullscreen ? "col-span-1" : "lg:col-span-4"} space-y-4`}>
          {selectedPoint && (
            <div className="surface-card p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <ProvenanceBadge isSynthetic={selectedPoint.location.is_synthetic} />
                <RiskBadge
                  category={(selectedPoint.risk_category as "Low") || "Unknown"}
                  score={selectedPoint.risk_index}
                  compact
                />
              </div>
              <h2 className="mt-2 text-base font-bold text-[var(--text-primary)]">
                {selectedPoint.location.location_name}
              </h2>
              <p className="text-xs text-[var(--text-secondary)]">
                {selectedPoint.location.district}, {selectedPoint.location.state}
              </p>
              <dl className="mt-3 space-y-1.5 text-xs">
                <div className="flex justify-between">
                  <dt className="text-[var(--text-secondary)]">Lat / Lon</dt>
                  <dd className="font-mono-data">
                    {selectedPoint.location.latitude.toFixed(4)}, {selectedPoint.location.longitude.toFixed(4)}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[var(--text-secondary)]">Elevation</dt>
                  <dd className="font-mono-data">{selectedPoint.location.elevation_m ?? "NULL"} m</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[var(--text-secondary)]">Historical Events</dt>
                  <dd className="font-mono-data">
                    {selectedPoint.assessment?.data_coverage.historical_sample_size ?? "—"}
                  </dd>
                </div>
              </dl>
              <div className="mt-3 flex gap-2">
                <Link
                  href={`/assess?location=${encodeURIComponent(selectedPoint.location.location_id)}&hazard=${disasterType}`}
                  className="flex min-h-[40px] flex-1 items-center justify-center rounded-lg bg-[#0B4F8A] px-3 text-xs font-semibold text-white hover:bg-[#093E6D]"
                >
                  Inspect Full Assessment
                </Link>
              </div>
            </div>
          )}

          {/* Accessible Tabular/Card Fallback List */}
          <div className="surface-card max-h-[260px] overflow-y-auto p-3">
            <h3 className="mb-2 text-xs font-bold uppercase tracking-wide text-[var(--text-muted)]">
              Accessible Station Table ({points.length})
            </h3>
            <div className="space-y-1.5">
              {points.map((pt) => (
                <button
                  key={pt.location.location_id}
                  type="button"
                  onClick={() => setSelectedId(pt.location.location_id)}
                  className={`flex min-h-[42px] w-full items-center justify-between rounded-lg border px-3 py-1.5 text-left text-xs ${
                    pt.location.location_id === selectedId
                      ? "border-[#0B4F8A] bg-sky-50"
                      : "border-[var(--border-hairline)] hover:bg-[var(--bg-subtle)]"
                  }`}
                >
                  <span className="truncate font-medium text-[var(--text-primary)]">
                    {pt.location.location_name}
                  </span>
                  <span className="font-mono-data ml-2 shrink-0 text-[11px] font-semibold">
                    {pt.risk_index !== null ? `${pt.risk_index} (${pt.risk_category})` : "Insufficient"}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
