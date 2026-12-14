"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AlertTriangle, CheckCircle2, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import { ProvenanceBadge } from "@/components/common/RiskBadge";

export default function ValidationPage() {
  const [selectedHazard, setSelectedHazard] = useState("flood");
  const [onlyRealCases, setOnlyRealCases] = useState(false);

  const { data: metrics } = useQuery({
    queryKey: ["model-metrics"],
    queryFn: () => api.getModelMetrics(),
  });

  const { data: backtest } = useQuery({
    queryKey: ["model-backtest", selectedHazard, onlyRealCases],
    queryFn: () =>
      api.getBacktesting({
        hazard_type: selectedHazard || undefined,
        only_real: onlyRealCases,
      }),
  });

  const hazardsMap = (metrics?.hazards as Record<string, Record<string, unknown>> | undefined) || {};
  const activeHazardInfo = hazardsMap[selectedHazard];
  const selectedTest = (activeHazardInfo?.selected_test_metrics as Record<string, unknown> | undefined) || {};
  const cm = (selectedTest?.confusion_matrix as Record<string, number> | undefined) || {};
  const featImp = (activeHazardInfo?.feature_importance as Array<{ feature: string; importance: number }> | undefined) || [];
  const candidates = (activeHazardInfo?.candidates as Record<string, Record<string, unknown>> | undefined) || {};

  const btSummary = (backtest?.summary as Record<string, unknown> | undefined) || {};
  const realSlice = (btSummary.real_events_summary as Record<string, unknown> | undefined) || {};
  const synSlice = (btSummary.synthetic_events_summary as Record<string, unknown> | undefined) || {};
  const missedReal = (btSummary.missed_real_events as Array<Record<string, unknown>> | undefined) || [];
  const cases = backtest?.cases || [];

  return (
    <div className="space-y-5">
      {/* Header & Hazard Selector */}
      <section className="surface-card p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-[var(--text-primary)]">
              <ShieldCheck className="h-5 w-5 text-[#0B4F8A]" aria-hidden="true" />
              <span>Model Validation & Historical Backtesting Center</span>
            </h2>
            <p className="mt-1 text-xs text-[var(--text-secondary)]">
              {String(metrics?.split_strategy || "Chronological split")} ·{" "}
              {String(metrics?.leakage_guard || "No post-event target leakage")}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Inspect model hazard"
              value={selectedHazard}
              onChange={(e) => setSelectedHazard(e.target.value)}
              className="min-h-[42px] rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
            >
              <option value="flood">Flood Model (Validated Prototype)</option>
              <option value="cyclone">Cyclone Model (Validated Prototype)</option>
              <option value="extreme_rainfall">Extreme Rainfall (Experimental)</option>
              <option value="heatwave">Heatwave (Experimental)</option>
              <option value="landslide">Landslide (Experimental)</option>
            </select>
          </div>
        </div>
      </section>

      {/* Holdout Metrics + Confusion Matrix */}
      {activeHazardInfo && (
        <section className="grid gap-4 lg:grid-cols-12">
          <div className="surface-card p-4 lg:col-span-7">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-[var(--text-primary)]">
                Chronological Holdout Metrics ({String(activeHazardInfo.selected_model)})
              </h3>
              <span className="font-mono-data rounded bg-sky-50 px-2 py-0.5 text-xs font-semibold text-[#0B4F8A]">
                v{String(metrics?.model_version)} · {String(activeHazardInfo.status)}
              </span>
            </div>
            <p className="mt-1 text-xs text-[var(--text-secondary)]">
              Train rows: {String(activeHazardInfo.train_rows)} ({String(activeHazardInfo.train_positives)} pos) · Test
              rows: {String(activeHazardInfo.test_rows)} ({String(activeHazardInfo.test_positives)} pos)
            </p>

            <div className="mt-3 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              {[
                { label: "Precision", val: selectedTest.precision },
                { label: "Recall", val: selectedTest.recall },
                { label: "F1-Score", val: selectedTest.f1_score },
                { label: "PR-AUC", val: selectedTest.pr_auc },
                { label: "ROC-AUC", val: selectedTest.roc_auc },
                { label: "Brier Score", val: selectedTest.brier_score },
                { label: "False Positive Rate", val: selectedTest.false_positive_rate },
                { label: "False Negative Rate", val: selectedTest.false_negative_rate },
              ].map((m) => (
                <div key={m.label} className="rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-subtle)] p-2.5">
                  <div className="text-[11px] text-[var(--text-secondary)]">{m.label}</div>
                  <div className="font-mono-data mt-0.5 text-base font-bold text-[var(--text-primary)]">
                    {m.val !== null && m.val !== undefined ? String(m.val) : "N/A"}
                  </div>
                </div>
              ))}
            </div>

            <h4 className="mt-4 text-xs font-bold uppercase tracking-wide text-[var(--text-muted)]">
              Model Benchmark Comparison (Holdout)
            </h4>
            <div className="mt-2 grid gap-2 sm:grid-cols-2">
              {Object.entries(candidates).map(([name, vals]) => (
                <div key={name} className="flex items-center justify-between rounded-lg border border-[var(--border-hairline)] p-2.5 text-xs">
                  <span className="font-semibold capitalize">{name.replace("_", " ")}</span>
                  <span className="font-mono-data">
                    F1: {String(vals.f1_score)} · PR-AUC: {String(vals.pr_auc)}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="surface-card p-4 lg:col-span-5">
            <h3 className="text-sm font-bold text-[var(--text-primary)]">Confusion Matrix & Top Features</h3>
            <div className="mt-3 grid grid-cols-2 gap-2 text-center text-xs">
              <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-2.5">
                <div className="text-[11px] text-emerald-800">True Negative (TN)</div>
                <div className="font-mono-data text-lg font-bold text-emerald-900">{cm.tn ?? 0}</div>
              </div>
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-2.5">
                <div className="text-[11px] text-amber-800">False Positive (FP)</div>
                <div className="font-mono-data text-lg font-bold text-amber-900">{cm.fp ?? 0}</div>
              </div>
              <div className="rounded-lg border border-red-200 bg-red-50 p-2.5">
                <div className="text-[11px] text-red-800">False Negative (FN)</div>
                <div className="font-mono-data text-lg font-bold text-red-900">{cm.fn ?? 0}</div>
              </div>
              <div className="rounded-lg border border-sky-200 bg-sky-50 p-2.5">
                <div className="text-[11px] text-sky-900">True Positive (TP)</div>
                <div className="font-mono-data text-lg font-bold text-[#0B4F8A]">{cm.tp ?? 0}</div>
              </div>
            </div>

            <div className="mt-4 h-44 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={featImp.slice(0, 6)} layout="vertical" margin={{ left: 10, right: 10 }}>
                  <XAxis type="number" tick={{ fontSize: 10 }} />
                  <YAxis type="category" dataKey="feature" width={125} tick={{ fontSize: 10 }} />
                  <Tooltip />
                  <Bar dataKey="importance" fill="#0B4F8A" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </section>
      )}

      {/* Rolling-Origin Backtest Separation: Real vs Synthetic */}
      <section className="surface-card p-4 sm:p-5">
        <h3 className="text-sm font-bold text-[var(--text-primary)]">
          Rolling-Origin Historical Backtest (Real vs Synthetic Separated)
        </h3>
        <p className="mt-1 text-xs text-[var(--text-secondary)]">
          Evaluated {String(btSummary.total_events_backtested ?? 0)} /{" "}
          {String(btSummary.total_historical_events_in_csv ?? 0)} historical events. Early events without sufficient
          prior training samples ({String(btSummary.early_insufficient_prior_data_events ?? 0)}) are evaluated with the
          transparent rule fallback and explicitly flagged.
        </p>

        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <div className="rounded-lg border border-teal-200 bg-teal-50 p-3.5 text-xs">
            <div className="font-bold text-teal-950">Verified Real Historical Events Only (NASA POWER Windows)</div>
            <div className="font-mono-data mt-2 grid grid-cols-2 gap-1.5 text-teal-900">
              <span>Events Detected: {String(realSlice.events_detected_tp ?? 0)} / {String(realSlice.events_total ?? 0)}</span>
              <span>Event Recall: {String(realSlice.recall_event_detection_rate ?? 0)}</span>
              <span>False Positive Rate: {String(realSlice.false_positive_rate ?? 0)}</span>
              <span>False Negative Rate: {String(realSlice.false_negative_rate ?? 0)}</span>
            </div>
          </div>

          <div className="rounded-lg border border-indigo-200 bg-indigo-50 p-3.5 text-xs">
            <div className="font-bold text-indigo-950">Seeded Synthetic Events (Seed 42 Baseline)</div>
            <div className="font-mono-data mt-2 grid grid-cols-2 gap-1.5 text-indigo-900">
              <span>Events Detected: {String(synSlice.events_detected_tp ?? 0)} / {String(synSlice.events_total ?? 0)}</span>
              <span>Event Recall: {String(synSlice.recall_event_detection_rate ?? 0)}</span>
              <span>False Positive Rate: {String(synSlice.false_positive_rate ?? 0)}</span>
              <span>Brier Score: {String(synSlice.brier_score ?? 0)}</span>
            </div>
          </div>
        </div>

        {/* Missed Real Historical Events Audit */}
        <div className="mt-4">
          <h4 className="flex items-center gap-1.5 text-xs font-bold text-amber-900">
            <AlertTriangle className="h-4 w-4 text-amber-600" />
            <span>Missed Verified Real Historical Events ({missedReal.length}) — Transparent Limitations</span>
          </h4>
          <p className="mt-0.5 text-[11px] text-[var(--text-secondary)]">
            Often caused by upstream dam releases (e.g. Hirakud/Idukki) or coarse 0.5° NASA POWER grid smoothing of localized storms.
          </p>
          <div className="mt-2 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {missedReal.map((m) => (
              <div key={String(m.record_id)} className="rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-xs">
                <div className="font-bold text-amber-950">{String(m.location_name)}</div>
                <div className="font-mono-data text-[11px] text-amber-900">
                  {String(m.target_date)} · {String(m.hazard_type)} · score {String(m.risk_score_indicator)}
                </div>
                <div className="mt-0.5 text-[10px] text-amber-800">{String(m.evaluation_mode)}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Individual Backtest Case Inspector */}
      <section className="surface-card p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-bold text-[var(--text-primary)]">Historical Test Case Inspector</h3>
          <label className="flex cursor-pointer items-center gap-2 text-xs font-medium">
            <input
              type="checkbox"
              checked={onlyRealCases}
              onChange={(e) => setOnlyRealCases(e.target.checked)}
              className="h-4 w-4"
            />
            <span>Show verified real events only</span>
          </label>
        </div>
        <div className="mt-3 grid gap-2 md:grid-cols-2">
          {cases.slice(0, 20).map((c) => {
            const detected = Boolean(c.elevated_risk_detected);
            const actual = Number(c.actual_event) === 1;
            return (
              <div
                key={`${String(c.record_id)}-${String(c.target_date)}`}
                className="rounded-lg border border-[var(--border-hairline)] p-3 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono-data font-bold">
                    {String(c.target_date)} · {String(c.location_name)}
                  </span>
                  <ProvenanceBadge isSynthetic={Boolean(c.is_synthetic)} />
                </div>
                <div className="mt-1 flex items-center justify-between">
                  <span>
                    Actual: <strong>{actual ? `Event (${String(c.severity)})` : "Non-event period"}</strong>
                  </span>
                  <span
                    className={`inline-flex items-center gap-1 font-semibold ${
                      (actual && detected) || (!actual && !detected) ? "text-emerald-700" : "text-red-700"
                    }`}
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    {String(c.outcome_classification).replace(/_/g, " ")} (score {String(c.risk_score_indicator)})
                  </span>
                </div>
                {Boolean(c.limitation_note) && (
                  <p className="mt-1 text-[11px] text-amber-800">{String(c.limitation_note)}</p>
                )}
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
