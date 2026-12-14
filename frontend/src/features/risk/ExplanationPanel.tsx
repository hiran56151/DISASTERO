"use client";

import React from "react";
import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { RiskAssessmentResponse } from "@/types/api";
import { ProvenanceBadge, RiskBadge } from "@/components/common/RiskBadge";

export function ExplanationPanel({ assessment }: { assessment: RiskAssessmentResponse }) {
  const chartData = assessment.contributing_factors.slice(0, 7).map((f) => ({
    name: f.label,
    contribution: Number(f.contribution.toFixed(3)),
    direction: f.direction,
  }));

  return (
    <div className="space-y-4">
      {/* Main Score + Subscores Card */}
      <div className="surface-card p-4 sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                {assessment.disaster_type.replace("_", " ")} Assessment
              </span>
              <ProvenanceBadge isSynthetic={assessment.location.is_synthetic} />
              {assessment.is_hypothetical && (
                <span className="rounded-md border border-purple-200 bg-purple-50 px-2 py-0.5 text-[11px] font-semibold text-purple-800">
                  Hypothetical Scenario
                </span>
              )}
              {assessment.hazard_support_status === "experimental" && (
                <span className="rounded-md border border-amber-200 bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
                  Experimental Hazard Model
                </span>
              )}
            </div>
            <h2 className="mt-1 text-lg font-bold text-[var(--text-primary)] sm:text-xl">
              {assessment.location.location_name}, {assessment.location.state}
            </h2>
            <p className="text-xs text-[var(--text-secondary)]">
              Assessment ID: <span className="font-mono-data">{assessment.assessment_id}</span> · Model:{" "}
              <span className="font-mono-data">{assessment.model_version}</span>
            </p>
          </div>

          <div className="flex flex-col items-start sm:items-end">
            <RiskBadge category={assessment.risk_category} score={assessment.risk_index} />
            <span className="mt-1 text-[11px] text-[var(--text-muted)]">
              Indicator score (0–100), not event probability
            </span>
          </div>
        </div>

        {assessment.status === "insufficient_data" ? (
          <div className="mt-4 rounded-lg border border-slate-300 bg-slate-50 p-4 text-sm text-slate-800">
            <p className="font-semibold">Score Withheld — Insufficient Data Coverage</p>
            <p className="mt-1 text-xs leading-relaxed text-slate-600">
              Coverage score is {Math.round(assessment.data_coverage.coverage_score * 100)}%. Missing critical
              observations prevent a reliable indicator calculation. Follow preparedness actions and consult
              official NDMA/IMD channels directly.
            </p>
          </div>
        ) : (
          assessment.sub_scores && (
            <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
              {[
                { label: "Weather / Hazard", val: assessment.sub_scores.hazard_weather_score },
                { label: "Historical Pattern", val: assessment.sub_scores.historical_pattern_score },
                { label: "Vulnerability", val: assessment.sub_scores.vulnerability_score },
                { label: "Exposure", val: assessment.sub_scores.exposure_score },
              ].map((s) => (
                <div key={s.label} className="rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-subtle)] p-3">
                  <div className="text-[11px] font-medium text-[var(--text-secondary)]">{s.label}</div>
                  <div className="font-mono-data mt-1 text-lg font-bold text-[var(--text-primary)]">
                    {s.val.toFixed(1)}
                    <span className="text-xs font-normal text-[var(--text-muted)]"> / 100</span>
                  </div>
                </div>
              ))}
            </div>
          )
        )}
      </div>

      {/* SHAP / Factor Contributions */}
      {chartData.length > 0 && (
        <div className="surface-card p-4 sm:p-5">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-[var(--text-primary)]">
                Why Was This Risk Level Assigned? ({assessment.explanation_method})
              </h3>
              <p className="text-xs text-[var(--text-secondary)]">
                Positive values push the hazard signal higher; negative values pull it lower.
              </p>
            </div>
          </div>

          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} layout="vertical" margin={{ top: 4, right: 20, left: 10, bottom: 4 }}>
                <XAxis type="number" tick={{ fontSize: 11, fill: "#475569" }} />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={150}
                  tick={{ fontSize: 11, fill: "#0F172A" }}
                />
                <Tooltip />
                <Bar dataKey="contribution" radius={[4, 4, 4, 4]}>
                  {chartData.map((entry, i) => (
                    <Cell
                      key={i}
                      fill={
                        entry.direction === "increases_risk"
                          ? "#C2410C"
                          : entry.direction === "decreases_risk"
                          ? "#0F766E"
                          : "#64748B"
                      }
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-3 space-y-2">
            {assessment.contributing_factors.map((f) => (
              <div
                key={f.feature}
                className="flex items-start gap-2.5 rounded-lg border border-[var(--border-hairline)] p-2.5 text-xs"
              >
                {f.direction === "increases_risk" ? (
                  <ArrowUpRight className="mt-0.5 h-4 w-4 shrink-0 text-orange-700" aria-hidden="true" />
                ) : f.direction === "decreases_risk" ? (
                  <ArrowDownRight className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
                ) : (
                  <Minus className="mt-0.5 h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
                )}
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold text-[var(--text-primary)]">{f.label}</span>
                    <span className="font-mono-data text-[11px] text-[var(--text-muted)]">
                      value: {f.value ?? "missing"} | contrib: {f.contribution >= 0 ? "+" : ""}
                      {f.contribution.toFixed(3)}
                    </span>
                  </div>
                  <p className="mt-0.5 text-[var(--text-secondary)]">{f.explanation}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Uncertainty, Coverage & Limitations */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="surface-card p-4">
          <h3 className="text-sm font-bold text-[var(--text-primary)]">Data Coverage & Uncertainty</h3>
          <dl className="mt-2.5 space-y-2 text-xs">
            <div className="flex justify-between gap-2">
              <dt className="text-[var(--text-secondary)]">Coverage Status</dt>
              <dd className="font-mono-data font-semibold">
                {assessment.data_coverage.status} ({Math.round(assessment.data_coverage.coverage_score * 100)}%)
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-[var(--text-secondary)]">Historical Evidence Mix</dt>
              <dd className="font-mono-data">
                {assessment.data_coverage.real_events_count} real / {assessment.data_coverage.synthetic_events_count} synthetic
              </dd>
            </div>
            <div className="text-[var(--text-secondary)]">
              <span className="font-semibold text-[var(--text-primary)]">Freshness: </span>
              {assessment.data_coverage.freshness_note}
            </div>
            {assessment.data_coverage.missing_fields.length > 0 && (
              <div className="rounded-md bg-amber-50 p-2 text-amber-900">
                <span className="font-semibold">Missing fields: </span>
                {assessment.data_coverage.missing_fields.join(", ")}
              </div>
            )}
          </dl>
        </div>

        <div className="surface-card p-4">
          <h3 className="text-sm font-bold text-[var(--text-primary)]">Preparedness & Limitations</h3>
          <ul className="mt-2 space-y-1.5 text-xs text-[var(--text-primary)]">
            {assessment.preparedness_recommendations.map((r, i) => (
              <li key={i} className="flex gap-2">
                <span className="font-bold text-[#0B4F8A]">•</span>
                <span>{r}</span>
              </li>
            ))}
          </ul>
          <div className="mt-3 border-t border-[var(--border-hairline)] pt-2 text-[11px] text-[var(--text-muted)]">
            {assessment.limitations.map((l, i) => (
              <p key={i} className="mt-1">
                {l}
              </p>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
