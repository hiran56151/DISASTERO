"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Lock, LogOut, RefreshCw, Upload } from "lucide-react";
import { api } from "@/lib/api";

export default function AdminPage() {
  const qc = useQueryClient();
  const [email, setEmail] = useState("admin@disastero.local");
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState("");
  const [datasetType, setDatasetType] = useState("historical_events");
  const [applyToDb, setApplyToDb] = useState(false);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadResult, setUploadResult] = useState<Record<string, unknown> | null>(null);

  const { data: me, refetch: refetchMe } = useQuery({
    queryKey: ["auth-me"],
    queryFn: () => api.getMe(),
  });

  const isAdmin = me?.authenticated && me?.role === "admin";

  const { data: health } = useQuery({
    queryKey: ["admin-health"],
    queryFn: () => api.health(),
  });

  const { data: versions = [] } = useQuery({
    queryKey: ["admin-versions"],
    queryFn: () => api.getModelVersions(),
  });

  const { data: auditLogs = [] } = useQuery({
    queryKey: ["admin-audits"],
    queryFn: () => api.getAuditLogs(),
    enabled: Boolean(isAdmin),
  });

  const loginMut = useMutation({
    mutationFn: () => api.login(email, password),
    onSuccess: (res) => {
      window.localStorage.setItem("dl_auth_token", res.access_token);
      setAuthError("");
      setPassword("");
      refetchMe();
      qc.invalidateQueries({ queryKey: ["admin-audits"] });
    },
    onError: (err: Error) => {
      setAuthError(err.message);
    },
  });

  const retrainMut = useMutation({
    mutationFn: () => api.retrainModels(),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-versions"] });
      qc.invalidateQueries({ queryKey: ["admin-audits"] });
    },
  });

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!uploadFile) return;
    const fd = new FormData();
    fd.append("dataset_type", datasetType);
    fd.append("apply_to_db", String(applyToDb));
    fd.append("file", uploadFile);
    const res = await api.uploadDataset(fd);
    setUploadResult(res);
    qc.invalidateQueries({ queryKey: ["admin-audits"] });
  };

  return (
    <div className="space-y-5">
      <section className="surface-card p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-[var(--text-primary)]">
              <Lock className="h-5 w-5 text-[#0B4F8A]" aria-hidden="true" />
              <span>Role-Protected Administration Console</span>
            </h2>
            <p className="mt-1 text-xs text-[var(--text-secondary)]">
              Administrative mutations (CSV ingestion, model retraining, audit logs) enforce server-side RBAC.
            </p>
          </div>
          {me?.authenticated && (
            <button
              type="button"
              onClick={() => {
                window.localStorage.removeItem("dl_auth_token");
                refetchMe();
              }}
              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg border border-[var(--border-strong)] px-3 text-xs font-semibold"
            >
              <LogOut className="h-3.5 w-3.5" /> Sign Out ({me.email})
            </button>
          )}
        </div>
      </section>

      {!isAdmin ? (
        <section className="surface-card max-w-md p-5">
          <h3 className="text-sm font-bold text-[var(--text-primary)]">Administrator Sign-In Required</h3>
          <p className="mt-1 text-xs text-[var(--text-secondary)]">
            Public users cannot invoke retraining or dataset mutation endpoints.
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              loginMut.mutate();
            }}
            className="mt-4 space-y-3"
          >
            <div>
              <label htmlFor="adm-email" className="block text-xs font-semibold">
                Admin Email
              </label>
              <input
                id="adm-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="mt-1 min-h-[44px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
              />
            </div>
            <div>
              <label htmlFor="adm-pass" className="block text-xs font-semibold">
                Password
              </label>
              <input
                id="adm-pass"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="mt-1 min-h-[44px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3 text-sm"
              />
            </div>
            {authError && <p className="text-xs font-semibold text-red-700">{authError}</p>}
            <button
              type="submit"
              disabled={loginMut.isPending}
              className="min-h-[44px] w-full rounded-lg bg-[#0B4F8A] text-sm font-semibold text-white hover:bg-[#093E6D]"
            >
              {loginMut.isPending ? "Authenticating..." : "Authenticate as Admin"}
            </button>
          </form>
        </section>
      ) : (
        <div className="space-y-5">
          {/* System Health & Retrain */}
          <section className="grid gap-4 md:grid-cols-2">
            <div className="surface-card p-4 text-xs">
              <h3 className="text-sm font-bold text-[var(--text-primary)]">System Health & Integrations</h3>
              <pre className="font-mono-data mt-2 overflow-x-auto rounded-lg bg-[var(--bg-subtle)] p-3 text-[11px]">
                {JSON.stringify(health, null, 2)}
              </pre>
            </div>

            <div className="surface-card space-y-3 p-4 text-xs">
              <h3 className="text-sm font-bold text-[var(--text-primary)]">Model Retraining & Version History</h3>
              <button
                type="button"
                disabled={retrainMut.isPending}
                onClick={() => retrainMut.mutate()}
                className="inline-flex min-h-[42px] items-center gap-1.5 rounded-lg bg-[#0B4F8A] px-4 text-xs font-semibold text-white hover:bg-[#093E6D]"
              >
                <RefreshCw className={`h-4 w-4 ${retrainMut.isPending ? "animate-spin" : ""}`} />
                <span>{retrainMut.isPending ? "Retraining Pipelines..." : "Trigger Full Model Retrain"}</span>
              </button>
              {retrainMut.isSuccess && (
                <p className="font-semibold text-emerald-700">Models retrained and artifacts reloaded.</p>
              )}
              <div className="space-y-1.5">
                {versions.map((v) => (
                  <div key={String(v.version_id)} className="flex justify-between rounded border border-[var(--border-hairline)] p-2">
                    <span className="font-semibold">{String(v.hazard_type)} ({String(v.algorithm)})</span>
                    <span className="font-mono-data">F1: {String(v.f1_score ?? "N/A")}</span>
                  </div>
                ))}
              </div>
            </div>
          </section>

          {/* CSV Upload & Validation */}
          <section className="surface-card p-4 text-xs">
            <h3 className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
              <Upload className="h-4 w-4 text-[#0B4F8A]" />
              <span>CSV Dataset Upload & Schema Validator</span>
            </h3>
            <form onSubmit={handleUpload} className="mt-3 flex flex-wrap items-center gap-3">
              <select
                aria-label="Dataset type"
                value={datasetType}
                onChange={(e) => setDatasetType(e.target.value)}
                className="min-h-[42px] rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-3"
              >
                <option value="locations">locations.csv</option>
                <option value="historical_events">historical_events.csv</option>
                <option value="weather_observations">weather_observations.csv</option>
              </select>
              <input
                type="file"
                accept=".csv"
                onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                className="text-xs"
              />
              <label className="flex items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={applyToDb}
                  onChange={(e) => setApplyToDb(e.target.checked)}
                  className="h-4 w-4"
                />
                <span>Commit validated rows to DB</span>
              </label>
              <button
                type="submit"
                disabled={!uploadFile}
                className="min-h-[42px] rounded-lg bg-[#0F766E] px-4 font-semibold text-white disabled:opacity-50"
              >
                Validate CSV
              </button>
            </form>
            {uploadResult && (
              <pre className="font-mono-data mt-3 overflow-x-auto rounded-lg bg-[var(--bg-subtle)] p-3 text-[11px]">
                {JSON.stringify(uploadResult, null, 2)}
              </pre>
            )}
          </section>

          {/* Audit Logs */}
          <section className="surface-card p-4 text-xs">
            <h3 className="text-sm font-bold text-[var(--text-primary)]">Recent Security & Audit Logs</h3>
            <div className="mt-2 space-y-1.5">
              {auditLogs.map((log) => (
                <div key={String(log.id)} className="flex flex-wrap justify-between gap-2 rounded border border-[var(--border-hairline)] p-2">
                  <span>
                    <strong>{String(log.action)}</strong> → {String(log.target)} ({String(log.actor_email)})
                  </span>
                  <span className="font-mono-data text-[var(--text-muted)]">
                    {String(log.status)} · {String(log.created_at)}
                  </span>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
