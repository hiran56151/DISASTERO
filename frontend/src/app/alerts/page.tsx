"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertOctagon, ExternalLink, RefreshCw, ShieldAlert } from "lucide-react";
import { api } from "@/lib/api";

export default function AlertsPage() {
  const [stateFilter, setStateFilter] = useState("");

  const { data, isLoading, refetch, isFetching } = useQuery({
    queryKey: ["official-alerts", stateFilter],
    queryFn: () => api.getAlerts(stateFilter || undefined),
  });

  const alerts = (data?.alerts as Array<Record<string, string>> | undefined) || [];
  const isAvailable = data?.status === "available";

  return (
    <div className="space-y-5">
      {/* Information Separation Header */}
      <section className="surface-card p-4 sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-[var(--text-primary)]">
              <ShieldAlert className="h-5 w-5 text-[#0B4F8A]" aria-hidden="true" />
              <span>Official Alerts Center (NDMA SACHET CAP Feed)</span>
            </h2>
            <p className="mt-1 text-xs text-[var(--text-secondary)]">
              Displays verified bulletins strictly from authorized government RSS/CAP feeds. Historical risk scores and
              what-if simulations are kept strictly separate from official emergency warnings.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <select
              aria-label="Filter official alerts by state"
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              className="min-h-[42px] rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-xs"
            >
              <option value="">All India</option>
              {["Odisha", "Andhra Pradesh", "West Bengal", "Tamil Nadu", "Kerala", "Assam", "Maharashtra"].map(
                (st) => (
                  <option key={st} value={st}>
                    {st}
                  </option>
                )
              )}
            </select>
            <button
              type="button"
              onClick={() => refetch()}
              disabled={isFetching}
              className="inline-flex min-h-[42px] items-center gap-1.5 rounded-lg bg-[#0B4F8A] px-3.5 text-xs font-semibold text-white hover:bg-[#093E6D]"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isFetching ? "animate-spin" : ""}`} />
              <span>Refresh Feed</span>
            </button>
          </div>
        </div>

        <div className="mt-3 grid gap-2 text-[11px] sm:grid-cols-4">
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-2 text-emerald-900">
            <strong>Official Warnings:</strong> Authoritative NDMA/IMD CAP bulletins shown on this page.
          </div>
          <div className="rounded-lg border border-sky-200 bg-sky-50 p-2 text-sky-900">
            <strong>Forecasts:</strong> Open-Meteo 7-day weather guidance on Dashboard.
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-2 text-slate-800">
            <strong>Historical Risk:</strong> Multi-year baseline indicators (not live warnings).
          </div>
          <div className="rounded-lg border border-purple-200 bg-purple-50 p-2 text-purple-900">
            <strong>Hypothetical Scenarios:</strong> What-if simulations only.
          </div>
        </div>
      </section>

      {isLoading ? (
        <div className="surface-card p-6 text-sm text-[var(--text-secondary)]">Querying NDMA SACHET CAP RSS...</div>
      ) : !isAvailable ? (
        <div role="alert" className="surface-card border-amber-300 bg-amber-50 p-5 text-sm text-amber-950">
          <div className="flex items-center gap-2 font-bold">
            <AlertOctagon className="h-5 w-5 text-amber-700" />
            <span>Official alert feed unavailable.</span>
          </div>
          <p className="mt-2 text-xs leading-relaxed">
            {String(
              data?.notice ||
                "An unavailable feed MUST NOT be interpreted as confirmation that no danger exists. Verify active warnings directly at https://sachet.ndma.gov.in or https://mausam.imd.gov.in."
            )}
          </p>
        </div>
      ) : (
        <section className="space-y-3">
          <div className="surface-card flex flex-wrap items-center justify-between gap-2 p-3 text-xs">
            <span className="font-semibold text-emerald-800">{String(data?.feed_label)}</span>
            <span className="font-mono-data text-[var(--text-muted)]">
              Last update: {String(data?.last_successful_update || "N/A")} · Count: {String(data?.alert_count ?? 0)}
            </span>
          </div>

          {alerts.length === 0 ? (
            <div className="surface-card p-5 text-xs text-[var(--text-secondary)]">{String(data?.notice)}</div>
          ) : (
            <div className="grid gap-3 md:grid-cols-2">
              {alerts.map((a, idx) => (
                <article key={idx} className="surface-card p-4 text-xs">
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="text-sm font-bold text-[var(--text-primary)]">{a.title}</h3>
                    <span className="shrink-0 rounded-full border border-amber-300 bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
                      {a.severity}
                    </span>
                  </div>
                  <dl className="mt-2 space-y-1 text-[var(--text-secondary)]">
                    <div>
                      <strong className="text-[var(--text-primary)]">Authority:</strong> {a.issuing_authority}
                    </div>
                    <div>
                      <strong className="text-[var(--text-primary)]">Affected Scope:</strong> {a.affected_location}
                    </div>
                    <div>
                      <strong className="text-[var(--text-primary)]">Issued:</strong> {a.issue_time} ·{" "}
                      <strong>Expiry:</strong> {a.expiry_time}
                    </div>
                  </dl>
                  {a.description && <p className="mt-2 line-clamp-3 text-[var(--text-secondary)]">{a.description}</p>}
                  <a
                    href={a.source_link}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="mt-3 inline-flex items-center gap-1 font-semibold text-[#0B4F8A] hover:underline"
                  >
                    <span>Verify Official Source</span>
                    <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                  </a>
                </article>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
