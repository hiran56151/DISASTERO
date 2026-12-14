"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, CloudRain, Download, MapPin, ShieldAlert, TrendingUp } from "lucide-react";
import { api } from "@/lib/api";
import type { DisasterType } from "@/types/api";
import { ProvenanceBadge, RiskBadge } from "@/components/common/RiskBadge";
import { ExplanationPanel } from "@/features/risk/ExplanationPanel";

export default function DashboardPage() {
  const [locationId, setLocationId] = useState("IND-OD-PURI");
  const [disasterType, setDisasterType] = useState<DisasterType>("flood");
  const [analysisPeriod, setAnalysisPeriod] = useState<string>("");
  const [includeSynthetic, setIncludeSynthetic] = useState(true);
  const [downloadingPdf, setDownloadingPdf] = useState(false);

  const { data: locations = [] } = useQuery({
    queryKey: ["locations"],
    queryFn: () => api.getLocations(),
  });

  const {
    data: assessment,
    isLoading: assessing,
    error: assessError,
  } = useQuery({
    queryKey: ["risk-assess", locationId, disasterType, analysisPeriod, includeSynthetic],
    queryFn: () =>
      api.assessRisk({
        location_id: locationId,
        disaster_type: disasterType,
        analysis_period: analysisPeriod || null,
        include_synthetic: includeSynthetic,
      }),
  });

  const { data: forecast } = useQuery({
    queryKey: ["forecast", locationId],
    queryFn: () => api.getForecast(locationId),
  });

  const selectedLocObj = locations.find((l) => l.location_id === locationId);
  const { data: alerts } = useQuery({
    queryKey: ["alerts", selectedLocObj?.state],
    queryFn: () => api.getAlerts(selectedLocObj?.state),
    enabled: Boolean(selectedLocObj?.state),
  });

  const handleDownloadPdf = async () => {
    setDownloadingPdf(true);
    try {
      await api.downloadPdfReport({
        location_id: locationId,
        disaster_type: disasterType,
        include_synthetic: includeSynthetic,
      });
    } finally {
      setDownloadingPdf(false);
    }
  };

  const currentWx = (forecast?.current as Record<string, number> | undefined) || undefined;
  const alertList = (alerts?.alerts as Array<Record<string, string>> | undefined) || [];

  return (
    <div className="space-y-5">
      {/* Filters Bar */}
      <section className="surface-card p-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div className="lg:col-span-2">
            <label htmlFor="dash-loc" className="block text-xs font-semibold text-[var(--text-secondary)]">
              Target Location
            </label>
            <select
              id="dash-loc"
              value={locationId}
              onChange={(e) => setLocationId(e.target.value)}
              className="mt-1 w-full min-h-[44px] rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              {locations.map((loc) => (
                <option key={loc.location_id} value={loc.location_id}>
                  {loc.location_name} ({loc.state}) {loc.is_synthetic ? "[Synthetic]" : ""}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="dash-hazard" className="block text-xs font-semibold text-[var(--text-secondary)]">
              Disaster Type
            </label>
            <select
              id="dash-hazard"
              value={disasterType}
              onChange={(e) => setDisasterType(e.target.value as DisasterType)}
              className="mt-1 w-full min-h-[44px] rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              <option value="flood">Flood</option>
              <option value="cyclone">Cyclone</option>
              <option value="extreme_rainfall">Extreme Rainfall (Exp.)</option>
              <option value="heatwave">Heatwave (Exp.)</option>
              <option value="landslide">Landslide (Exp.)</option>
            </select>
          </div>

          <div>
            <label htmlFor="dash-period" className="block text-xs font-semibold text-[var(--text-secondary)]">
              Analysis Period
            </label>
            <select
              id="dash-period"
              value={analysisPeriod}
              onChange={(e) => setAnalysisPeriod(e.target.value)}
              className="mt-1 w-full min-h-[44px] rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              <option value="">Latest Snapshot</option>
              <option value="2024">2024 Observations</option>
              <option value="2023">2023 Observations</option>
              <option value="2020">2020 Observations</option>
              <option value="2019">2019 Observations</option>
            </select>
          </div>

          <div className="flex flex-col justify-between gap-2">
            <label className="flex min-h-[24px] cursor-pointer items-center gap-2 text-xs font-medium text-[var(--text-secondary)]">
              <input
                type="checkbox"
                checked={includeSynthetic}
                onChange={(e) => setIncludeSynthetic(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300"
              />
              <span>Include synthetic data</span>
            </label>
            <button
              type="button"
              onClick={handleDownloadPdf}
              disabled={downloadingPdf || !assessment}
              className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-lg bg-[#0B4F8A] px-3 text-xs font-semibold text-white hover:bg-[#093E6D] disabled:opacity-50"
            >
              <Download className="h-4 w-4" aria-hidden="true" />
              <span>{downloadingPdf ? "Generating PDF..." : "Export PDF Report"}</span>
            </button>
          </div>
        </div>
      </section>

      {/* Top KPI Row */}
      {assessing && (
        <div className="surface-card p-6 text-sm text-[var(--text-secondary)]">
          Calculating backend risk indicators and SHAP attributions...
        </div>
      )}
      {assessError && (
        <div role="alert" className="surface-card border-red-300 bg-red-50 p-4 text-sm text-red-800">
          Unable to load backend assessment. Ensure the FastAPI server is running on port 8000.
        </div>
      )}

      {assessment && (
        <>
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="surface-card p-4">
              <div className="text-xs font-semibold text-[var(--text-muted)]">Historical Risk Indicator</div>
              <div className="mt-2">
                <RiskBadge category={assessment.risk_category} score={assessment.risk_index} />
              </div>
              <p className="mt-2 text-[11px] text-[var(--text-secondary)]">
                Non-probability multi-factor indicator
              </p>
            </div>

            <div className="surface-card p-4">
              <div className="text-xs font-semibold text-[var(--text-muted)]">Historical Events Recorded</div>
              <div className="font-mono-data mt-1 text-2xl font-bold text-[var(--text-primary)]">
                {assessment.data_coverage.historical_sample_size}
              </div>
              <p className="mt-1 text-[11px] text-[var(--text-secondary)]">
                {assessment.data_coverage.real_events_count} verified real ·{" "}
                {assessment.data_coverage.synthetic_events_count} synthetic
              </p>
            </div>

            <div className="surface-card p-4">
              <div className="text-xs font-semibold text-[var(--text-muted)]">Data Coverage Score</div>
              <div className="font-mono-data mt-1 text-2xl font-bold text-[var(--text-primary)]">
                {Math.round(assessment.data_coverage.coverage_score * 100)}%
              </div>
              <p className="mt-1 text-[11px] capitalize text-[var(--text-secondary)]">
                Status: {assessment.data_coverage.status.replace("_", " ")}
              </p>
            </div>

            <div className="surface-card p-4">
              <div className="text-xs font-semibold text-[var(--text-muted)]">Live Weather (Open-Meteo)</div>
              {forecast?.status === "available" && currentWx ? (
                <>
                  <div className="font-mono-data mt-1 text-2xl font-bold text-[var(--text-primary)]">
                    {currentWx.temperature_2m}°C
                  </div>
                  <p className="mt-1 text-[11px] text-[var(--text-secondary)]">
                    Wind {currentWx.wind_speed_10m} km/h · Rain {currentWx.precipitation} mm
                  </p>
                </>
              ) : (
                <p className="mt-2 text-xs text-amber-800">
                  Live weather feed unavailable; displaying historical archive.
                </p>
              )}
            </div>
          </section>

          {/* Official Warnings & Quick Links */}
          <section className="grid gap-4 lg:grid-cols-3">
            <div className="surface-card p-4 lg:col-span-2">
              <div className="flex items-center justify-between gap-2">
                <h2 className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
                  <AlertTriangle className="h-4 w-4 text-amber-600" aria-hidden="true" />
                  <span>Verified Official Warnings ({selectedLocObj?.state || "India"})</span>
                </h2>
                <Link href="/alerts" className="text-xs font-semibold text-[#0B4F8A] hover:underline">
                  All Alerts →
                </Link>
              </div>
              {alerts?.status === "available" ? (
                alertList.length > 0 ? (
                  <div className="mt-3 space-y-2">
                    {alertList.slice(0, 3).map((a, idx) => (
                      <div key={idx} className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs">
                        <div className="flex items-center justify-between gap-2 font-bold text-amber-950">
                          <span>{a.title}</span>
                          <span className="rounded bg-amber-200 px-1.5 py-0.5 text-[10px]">{a.severity}</span>
                        </div>
                        <p className="mt-1 text-amber-900">
                          {a.issuing_authority} · {a.issue_time}
                        </p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="mt-3 text-xs text-[var(--text-secondary)]">{String(alerts.notice)}</p>
                )
              ) : (
                <p className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                  {String(alerts?.notice || "Official alert feed unavailable. Verify directly on sachet.ndma.gov.in.")}
                </p>
              )}
            </div>

            <div className="surface-card flex flex-col justify-between p-4">
              <div>
                <h2 className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
                  <MapPin className="h-4 w-4 text-[#0B4F8A]" aria-hidden="true" />
                  <span>Location Snapshot</span>
                </h2>
                <dl className="mt-2.5 space-y-1.5 text-xs">
                  <div className="flex justify-between">
                    <dt className="text-[var(--text-secondary)]">Coordinates</dt>
                    <dd className="font-mono-data">
                      {assessment.location.latitude.toFixed(3)}, {assessment.location.longitude.toFixed(3)}
                    </dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[var(--text-secondary)]">Elevation</dt>
                    <dd className="font-mono-data">{assessment.location.elevation_m ?? "NULL"} m</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[var(--text-secondary)]">Coast Distance</dt>
                    <dd className="font-mono-data">{assessment.location.distance_to_coast_km ?? "NULL"} km</dd>
                  </div>
                </dl>
              </div>
              <div className="mt-4 flex flex-wrap gap-2">
                <Link
                  href={`/simulator?location=${encodeURIComponent(locationId)}&hazard=${disasterType}`}
                  className="inline-flex min-h-[38px] flex-1 items-center justify-center gap-1 rounded-lg border border-slate-300 px-2.5 text-xs font-semibold hover:bg-slate-50"
                >
                  <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>What-If</span>
                </Link>
                <Link
                  href="/map"
                  className="inline-flex min-h-[38px] flex-1 items-center justify-center gap-1 rounded-lg bg-[#0F766E] px-2.5 text-xs font-semibold text-white hover:bg-[#0B5D57]"
                >
                  <CloudRain className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Risk Map</span>
                </Link>
              </div>
            </div>
          </section>

          {/* Explainable AI Breakdown */}
          <ExplanationPanel assessment={assessment} />

          {/* Recent Historical Evidence Table / Cards */}
          <section className="surface-card p-4 sm:p-5">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h3 className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
                <ShieldAlert className="h-4 w-4 text-[#0B4F8A]" aria-hidden="true" />
                <span>Supporting Historical Events ({assessment.historical_references.length})</span>
              </h3>
              <Link href="/analytics" className="text-xs font-semibold text-[#0B4F8A] hover:underline">
                Full Historical Analytics →
              </Link>
            </div>
            {assessment.historical_references.length === 0 ? (
              <p className="text-xs text-[var(--text-secondary)]">
                No matching historical events for this filter.
              </p>
            ) : (
              <div className="grid gap-3 md:grid-cols-2">
                {assessment.historical_references.map((ev) => (
                  <div
                    key={ev.event_id}
                    className="rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-subtle)] p-3 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-mono-data font-bold text-[var(--text-primary)]">{ev.event_date}</span>
                      <ProvenanceBadge isSynthetic={ev.is_synthetic} />
                    </div>
                    <div className="mt-1 font-semibold capitalize text-[var(--text-primary)]">
                      {ev.event_type.replace("_", " ")} · Severity: {ev.severity} ({ev.severity_score}/100)
                    </div>
                    <div className="mt-1 text-[11px] text-[var(--text-secondary)]">Source: {ev.source}</div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
