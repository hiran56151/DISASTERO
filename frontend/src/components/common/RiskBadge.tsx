import React from "react";
import { AlertOctagon, AlertTriangle, CheckCircle2, HelpCircle, ShieldAlert } from "lucide-react";
import type { RiskCategory } from "@/types/api";

const RISK_STYLES: Record<
  RiskCategory,
  { bg: string; text: string; border: string; icon: React.ComponentType<{ className?: string }> }
> = {
  Low: {
    bg: "bg-emerald-50",
    text: "text-emerald-800",
    border: "border-emerald-300",
    icon: CheckCircle2,
  },
  Moderate: {
    bg: "bg-amber-50",
    text: "text-amber-800",
    border: "border-amber-300",
    icon: AlertTriangle,
  },
  High: {
    bg: "bg-orange-50",
    text: "text-orange-800",
    border: "border-orange-300",
    icon: ShieldAlert,
  },
  Critical: {
    bg: "bg-red-50",
    text: "text-red-800",
    border: "border-red-300",
    icon: AlertOctagon,
  },
  Unknown: {
    bg: "bg-slate-100",
    text: "text-slate-700",
    border: "border-slate-300",
    icon: HelpCircle,
  },
};

export function RiskBadge({
  category,
  score,
  compact = false,
}: {
  category: RiskCategory;
  score?: number | null;
  compact?: boolean;
}) {
  const cfg = RISK_STYLES[category] || RISK_STYLES.Unknown;
  const Icon = cfg.icon;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-semibold ${cfg.bg} ${cfg.text} ${cfg.border} ${
        compact ? "px-2 py-0.5 text-xs" : "px-3 py-1 text-xs"
      }`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>{category}</span>
      {score !== undefined && score !== null && (
        <span className="font-mono-data ml-0.5 opacity-90">({score}/100)</span>
      )}
    </span>
  );
}

export function ProvenanceBadge({ isSynthetic }: { isSynthetic: boolean }) {
  if (isSynthetic) {
    return (
      <span className="inline-flex items-center rounded-md border border-indigo-200 bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-800">
        Synthetic (Seed 42)
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-md border border-teal-200 bg-teal-50 px-2 py-0.5 text-[11px] font-medium text-teal-800">
      Verified Real Record
    </span>
  );
}
