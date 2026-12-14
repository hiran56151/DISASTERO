"use client";

import React from "react";
import { Info, PhoneCall } from "lucide-react";
import { useAppPrefs } from "@/hooks/useAppPrefs";

export function ResponsibleAiBanner() {
  const { t, isOnline } = useAppPrefs();
  return (
    <div className="mb-4 space-y-2">
      {!isOnline && (
        <div
          role="alert"
          className="flex items-center justify-between gap-2 rounded-lg border border-amber-300 bg-amber-50 px-3.5 py-2 text-xs font-medium text-amber-900"
        >
          <span>{t("offline_notice")}</span>
        </div>
      )}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs text-slate-700">
        <div className="flex items-center gap-2">
          <Info className="h-4 w-4 shrink-0 text-[#0B4F8A]" aria-hidden="true" />
          <span>{t("disclaimer_short")}</span>
        </div>
        <a
          href="tel:112"
          className="inline-flex min-h-[32px] items-center gap-1 rounded-md border border-red-200 bg-red-50 px-2.5 py-1 font-semibold text-red-800 hover:bg-red-100"
        >
          <PhoneCall className="h-3.5 w-3.5" aria-hidden="true" />
          <span>{t("emergency_call")}</span>
        </a>
      </div>
    </div>
  );
}
