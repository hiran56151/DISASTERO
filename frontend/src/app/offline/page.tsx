"use client";

import React, { useEffect, useState } from "react";
import { PhoneCall, WifiOff } from "lucide-react";

interface OfflineData {
  last_updated: string;
  note: string;
  helplines: Array<{ name: string; number: string }>;
  flood_actions: string[];
  cyclone_actions: string[];
}

export default function OfflinePage() {
  const [data, setData] = useState<OfflineData | null>(null);

  useEffect(() => {
    fetch("/offline-guidance.json")
      .then((r) => r.json())
      .then(setData)
      .catch(() => null);
  }, []);

  return (
    <div className="space-y-4">
      <div className="surface-card border-amber-300 bg-amber-50 p-5">
        <div className="flex items-center gap-2.5 text-amber-900">
          <WifiOff className="h-5 w-5 shrink-0" aria-hidden="true" />
          <h2 className="text-lg font-bold">Offline Emergency Preparedness Resource Library</h2>
        </div>
        <p className="mt-2 text-sm text-amber-900">
          {data?.note ||
            "Offline reference guidance only. Live forecasts and official alerts cannot be fetched while offline."}
        </p>
        {data && (
          <p className="font-mono-data mt-1 text-xs text-amber-800">
            Cached guidance updated: {data.last_updated}
          </p>
        )}
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <div className="surface-card p-4">
          <h3 className="flex items-center gap-2 text-sm font-bold text-red-800">
            <PhoneCall className="h-4 w-4" aria-hidden="true" />
            Verified National Helplines (India)
          </h3>
          <ul className="mt-3 space-y-2 text-sm">
            {(data?.helplines || [
              { name: "National Emergency (ERSS)", number: "112" },
              { name: "Ambulance", number: "108 / 102" },
              { name: "Fire", number: "101" },
            ]).map((h) => (
              <li key={h.name} className="flex items-center justify-between border-b border-slate-100 pb-1.5">
                <span className="text-xs text-slate-700">{h.name}</span>
                <a href={`tel:${h.number.split(" ")[0]}`} className="font-mono-data font-bold text-[#0B4F8A]">
                  {h.number}
                </a>
              </li>
            ))}
          </ul>
        </div>

        <div className="surface-card p-4">
          <h3 className="text-sm font-bold text-slate-900">Flood General Safety</h3>
          <ul className="mt-3 space-y-2 text-xs leading-relaxed text-slate-700">
            {(data?.flood_actions || []).map((a, i) => (
              <li key={i}>• {a}</li>
            ))}
          </ul>
        </div>

        <div className="surface-card p-4">
          <h3 className="text-sm font-bold text-slate-900">Cyclone General Safety</h3>
          <ul className="mt-3 space-y-2 text-xs leading-relaxed text-slate-700">
            {(data?.cyclone_actions || []).map((a, i) => (
              <li key={i}>• {a}</li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
