"use client";

import React, { useEffect, useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppPrefsProvider } from "@/hooks/useAppPrefs";

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 60 * 1000,
            retry: 1,
            refetchOnWindowFocus: false,
          },
        },
      })
  );

  const [swUpdateAvailable, setSwUpdateAvailable] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined" || !("serviceWorker" in navigator)) return;
    navigator.serviceWorker
      .register("/sw.js")
      .then((reg) => {
        reg.addEventListener("updatefound", () => {
          const worker = reg.installing;
          if (!worker) return;
          worker.addEventListener("statechange", () => {
            if (worker.state === "installed" && navigator.serviceWorker.controller) {
              setSwUpdateAvailable(true);
            }
          });
        });
      })
      .catch(() => {
        // non-blocking SW registration
      });
  }, []);

  return (
    <QueryClientProvider client={queryClient}>
      <AppPrefsProvider>
        {swUpdateAvailable && (
          <div
            role="status"
            className="fixed bottom-20 right-4 z-50 flex items-center gap-3 rounded-lg border border-sky-300 bg-white px-4 py-2.5 text-sm text-slate-900 shadow-md lg:bottom-4"
          >
            <span>An updated version of DISASTERO is ready.</span>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="rounded-md bg-[#0B4F8A] px-3 py-1 text-xs font-semibold text-white hover:bg-[#093E6D]"
            >
              Refresh
            </button>
          </div>
        )}
        {children}
      </AppPrefsProvider>
    </QueryClientProvider>
  );
}
