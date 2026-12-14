"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Database, Lock } from "lucide-react";
import { api } from "@/lib/api";

export default function DataCenterPage() {
  const { data: quality } = useQuery({
    queryKey: ["data-quality"],
    queryFn: () => api.getDataQuality(),
  });

  const { data: sources } = useQuery({
    queryKey: ["data-sources"],
    queryFn: () => api.getDataSources(),
  });

  const locStats = (quality?.locations as Record<string, unknown> | undefined) || {};
  const evtStats = (quality?.historical_events as Record<string, unknown> | undefined) || {};
  const obsStats = (quality?.weather_observations as Record<string, unknown> | undefined) || {};

  return (
    <div className="space-y-5">
      <section className="surface-card p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-[var(--text-primary)]">
              <Database className="h-5 w-5 text-[#0B4F8A]" aria-hidden="true" />
              <span>Data Transparency & Provenance Center</span>
            </h2>
            <p className="mt-1 text-xs text-[var(--text-secondary)]">
              Full disclosure of record counts, verified vs synthetic provenance, NULL handling, and external feed licensing.
            </p>
          </div>
          <Link
            href="/admin"
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg border border-[var(--border-strong)] px-3 text-xs font-semibold hover:bg-[var(--bg-subtle)]"
          >
            <Lock className="h-3.5 w-3.5" />
            <span>Admin CSV Upload</span>
          </Link>
        </div>
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        {[
          { title: "Locations (`locations.csv`)", data: locStats },
          { title: "Historical Events (`historical_events.csv`)", data: evtStats },
          { title: "Weather Observations (`weather_observations.csv`)", data: obsStats },
        ].map((ds) => {
          const missing = (ds.data.missing_counts as Record<string, number> | undefined) || {};
          return (
            <div key={ds.title} className="surface-card p-4 text-xs">
              <h3 className="text-sm font-bold text-[var(--text-primary)]">{ds.title}</h3>
              <dl className="mt-3 space-y-1.5">
                <div className="flex justify-between">
                  <dt className="text-[var(--text-secondary)]">Total Records</dt>
                  <dd className="font-mono-data font-bold">{String(ds.data.total ?? 0)}</dd>
                </div>
                <div className="flex justify-between text-teal-800">
                  <dt>Verified Real Records</dt>
                  <dd className="font-mono-data font-bold">{String(ds.data.real_count ?? 0)}</dd>
                </div>
                <div className="flex justify-between text-indigo-800">
                  <dt>Seeded Synthetic Records</dt>
                  <dd className="font-mono-data font-bold">{String(ds.data.synthetic_count ?? 0)}</dd>
                </div>
                {Boolean(ds.data.date_min) && (
                  <div className="flex justify-between">
                    <dt className="text-[var(--text-secondary)]">Date Span</dt>
                    <dd className="font-mono-data">
                      {String(ds.data.date_min)} → {String(ds.data.date_max)}
                    </dd>
                  </div>
                )}
              </dl>
              <div className="mt-3 border-t border-[var(--border-hairline)] pt-2">
                <div className="font-semibold text-[var(--text-primary)]">Preserved NULL Fields:</div>
                <ul className="mt-1 space-y-0.5 text-[11px] text-[var(--text-secondary)]">
                  {Object.entries(missing).map(([col, cnt]) => (
                    <li key={col}>
                      <span className="font-mono-data">{col}</span>: {cnt} nulls
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          );
        })}
      </section>

      <section className="grid gap-4 md:grid-cols-2">
        <div className="surface-card p-4 text-xs">
          <h3 className="text-sm font-bold text-[var(--text-primary)]">Data Sources & Attribution</h3>
          <div className="mt-2 space-y-2 text-[var(--text-secondary)]">
            <p>
              <strong>Events:</strong>{" "}
              {((sources?.historical_events_sources as string[] | undefined) || []).join(" · ")}
            </p>
            <p>
              <strong>Observations:</strong>{" "}
              {((sources?.weather_observations_sources as string[] | undefined) || []).join(" · ")}
            </p>
            <p>
              <strong>External APIs:</strong> Open-Meteo (CC BY 4.0), NASA POWER (Public Domain), NDMA SACHET CAP RSS.
            </p>
          </div>
        </div>

        <div className="surface-card p-4 text-xs">
          <h3 className="text-sm font-bold text-[var(--text-primary)]">Key Methodological Assumptions & Limits</h3>
          <ul className="mt-2 space-y-1.5 leading-relaxed text-[var(--text-secondary)]">
            <li>• Unknown municipal capacities (`shelter_count`, `hospital_count`, `drainage_capacity`) are kept NULL on real districts rather than fabricated.</li>
            <li>• Composite Risk Index (0–100) uses documented prototype weights and is not a statistical occurrence probability.</li>
            <li>• Coarse 0.5° NASA POWER grid cells smooth localized peak cyclone eyewall gusts and hyper-local cloudbursts.</li>
            <li>• Upstream dam releases (e.g. Hirakud / Idukki) require reservoir inflow telemetry not yet included in public CSVs.</li>
          </ul>
        </div>
      </section>
    </div>
  );
}
