"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { AlertTriangle, RotateCcw, SlidersHorizontal } from "lucide-react";
import { api } from "@/lib/api";
import type { DisasterType, SimulationComparisonResponse } from "@/types/api";
import { RiskBadge } from "@/components/common/RiskBadge";
import { ExplanationPanel } from "@/features/risk/ExplanationPanel";
import { Scenario3DMap } from "@/features/simulator/Scenario3DMap";

function SimulatorContent() {
  const params = useSearchParams();
  const [locationId, setLocationId] = useState(params.get("location") || "IND-OD-PURI");
  const [disasterType, setDisasterType] = useState<DisasterType>(
    (params.get("hazard") as DisasterType) || "flood"
  );

  const [rainfallMm, setRainfallMm] = useState(145);
  const [rainfallDuration, setRainfallDuration] = useState(3);
  const [windSpeed, setWindSpeed] = useState(65);
  const [windGust, setWindGust] = useState(88);
  const [temperatureC, setTemperatureC] = useState(29);
  const [riverLevel, setRiverLevel] = useState(6.8);
  const [soilMoisture, setSoilMoisture] = useState(0.82);
  const [exposureMult, setExposureMult] = useState(1.1);
  const [drainageCap, setDrainageCap] = useState(0.35);

  const { data: locations = [] } = useQuery({
    queryKey: ["sim-locs"],
    queryFn: () => api.getLocations(),
  });

  const mutation = useMutation<SimulationComparisonResponse>({
    mutationFn: () =>
      api.simulateRisk({
        location_id: locationId,
        disaster_type: disasterType,
        overrides: {
          rainfall_mm: rainfallMm,
          rainfall_duration_days: rainfallDuration,
          rainfall_3day_mm: Math.round(rainfallMm * Math.min(rainfallDuration, 3) * 0.85),
          wind_speed_kmh: windSpeed,
          wind_gust_kmh: windGust,
          temperature_c: temperatureC,
          river_water_level_m: riverLevel,
          soil_moisture: soilMoisture,
          population_exposure_multiplier: exposureMult,
          drainage_capacity: drainageCap,
        },
      }),
  });

  useEffect(() => {
    mutation.mutate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [locationId, disasterType]);

  const resetDefaults = () => {
    setRainfallMm(145);
    setRainfallDuration(3);
    setWindSpeed(65);
    setWindGust(88);
    setTemperatureC(29);
    setRiverLevel(6.8);
    setSoilMoisture(0.82);
    setExposureMult(1.1);
    setDrainageCap(0.35);
  };

  const applyPreset = (preset: "baseline" | "fani" | "kerala" | "cloudburst") => {
    if (preset === "baseline") {
      setRainfallMm(35);
      setRainfallDuration(2);
      setWindSpeed(18);
      setWindGust(26);
      setTemperatureC(29);
      setRiverLevel(2.8);
      setSoilMoisture(0.42);
      setExposureMult(1.0);
      setDrainageCap(0.65);
    } else if (preset === "fani") {
      setDisasterType("cyclone");
      setRainfallMm(165);
      setRainfallDuration(2);
      setWindSpeed(175);
      setWindGust(205);
      setTemperatureC(27);
      setRiverLevel(5.8);
      setSoilMoisture(0.82);
      setExposureMult(1.2);
      setDrainageCap(0.35);
    } else if (preset === "kerala") {
      setDisasterType("flood");
      setRainfallMm(240);
      setRainfallDuration(5);
      setWindSpeed(34);
      setWindGust(48);
      setTemperatureC(25);
      setRiverLevel(9.4);
      setSoilMoisture(0.95);
      setExposureMult(1.15);
      setDrainageCap(0.28);
    } else {
      setDisasterType("flood");
      setRainfallMm(295);
      setRainfallDuration(2);
      setWindSpeed(45);
      setWindGust(64);
      setTemperatureC(28);
      setRiverLevel(8.2);
      setSoilMoisture(0.91);
      setExposureMult(1.4);
      setDrainageCap(0.12);
    }
  };

  const simRes = mutation.data;
  const activeLocationObj = locations.find((l) => l.location_id === locationId);

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-purple-300 bg-purple-50 p-3.5 text-xs font-medium text-purple-950">
        <strong>Hypothetical Scenario Mode:</strong> Every simulated calculation below is hypothetical and
        recalculated by the backend ML & scoring engine. Simulated outputs never represent official forecasts or warnings.
      </div>

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Controls */}
        <section className="surface-card space-y-4 p-4 sm:p-5 lg:col-span-5">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-bold text-[var(--text-primary)]">
              <SlidersHorizontal className="h-4 w-4 text-[#0B4F8A]" aria-hidden="true" />
              <span>Scenario Parameters</span>
            </h2>
            <button
              type="button"
              onClick={resetDefaults}
              className="inline-flex min-h-[34px] items-center gap-1 rounded-md border border-[var(--border-hairline)] px-2.5 text-xs font-medium hover:bg-[var(--bg-subtle)]"
            >
              <RotateCcw className="h-3 w-3" /> Reset
            </button>
          </div>

          {/* Stress-Test Presets */}
          <div className="space-y-1.5">
            <span className="block text-[11px] font-semibold uppercase tracking-wide text-[var(--text-muted)]">
              One-Click Stress Presets
            </span>
            <div className="grid grid-cols-2 gap-1.5">
              {[
                { id: "baseline", label: "Normal Monsoon" },
                { id: "fani", label: "Cyclone Fani Analog" },
                { id: "kerala", label: "5-Day Extreme Monsoon" },
                { id: "cloudburst", label: "Drainage Failure + Burst" },
              ].map((p) => (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => applyPreset(p.id as "baseline" | "fani" | "kerala" | "cloudburst")}
                  className="min-h-[34px] rounded-md border border-[var(--border-hairline)] bg-[var(--bg-subtle)] px-2 py-1 text-left text-[11px] font-medium hover:border-[#0B4F8A]"
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="sim-loc" className="block text-xs font-semibold text-[var(--text-secondary)]">
                Location
              </label>
              <select
                id="sim-loc"
                value={locationId}
                onChange={(e) => setLocationId(e.target.value)}
                className="mt-1 min-h-[42px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2.5 text-xs"
              >
                {locations.map((l) => (
                  <option key={l.location_id} value={l.location_id}>
                    {l.location_name} ({l.state})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="sim-haz" className="block text-xs font-semibold text-[var(--text-secondary)]">
                Hazard
              </label>
              <select
                id="sim-haz"
                value={disasterType}
                onChange={(e) => setDisasterType(e.target.value as DisasterType)}
                className="mt-1 min-h-[42px] w-full rounded-lg border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2.5 text-xs"
              >
                <option value="flood">Flood</option>
                <option value="cyclone">Cyclone</option>
                <option value="extreme_rainfall">Extreme Rainfall (Exp.)</option>
                <option value="heatwave">Heatwave (Exp.)</option>
                <option value="landslide">Landslide (Exp.)</option>
              </select>
            </div>
          </div>

          {[
            { id: "rain", label: "24h Rainfall (mm)", value: rainfallMm, set: setRainfallMm, min: 0, max: 600, step: 5 },
            { id: "dur", label: "Rainfall Duration (days)", value: rainfallDuration, set: setRainfallDuration, min: 1, max: 14, step: 1 },
            { id: "wind", label: "Sustained Wind (km/h)", value: windSpeed, set: setWindSpeed, min: 5, max: 260, step: 5 },
            { id: "gust", label: "Wind Gust (km/h)", value: windGust, set: setWindGust, min: 10, max: 320, step: 5 },
            { id: "temp", label: "Temperature (°C)", value: temperatureC, set: setTemperatureC, min: 10, max: 52, step: 1 },
            { id: "river", label: "River Water Level (m)", value: riverLevel, set: setRiverLevel, min: 0.5, max: 16, step: 0.2 },
            { id: "soil", label: "Soil Moisture (0–1)", value: soilMoisture, set: setSoilMoisture, min: 0.05, max: 1.0, step: 0.05 },
            { id: "drain", label: "Drainage Capacity (0–1)", value: drainageCap, set: setDrainageCap, min: 0.05, max: 1.0, step: 0.05 },
            { id: "exp", label: "Exposure Multiplier", value: exposureMult, set: setExposureMult, min: 0.5, max: 2.5, step: 0.1 },
          ].map((ctl) => (
            <div key={ctl.id} className="space-y-1">
              <div className="flex items-center justify-between gap-2 text-xs">
                <label htmlFor={`slider-${ctl.id}`} className="font-medium text-[var(--text-primary)]">
                  {ctl.label}
                </label>
                <input
                  type="number"
                  aria-label={`${ctl.label} numeric`}
                  value={ctl.value}
                  min={ctl.min}
                  max={ctl.max}
                  step={ctl.step}
                  onChange={(e) => ctl.set(Number(e.target.value))}
                  className="font-mono-data w-20 rounded border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 py-1 text-right text-xs"
                />
              </div>
              <input
                id={`slider-${ctl.id}`}
                type="range"
                min={ctl.min}
                max={ctl.max}
                step={ctl.step}
                value={ctl.value}
                onChange={(e) => ctl.set(Number(e.target.value))}
                className="h-2 w-full cursor-pointer accent-[#0B4F8A]"
              />
            </div>
          ))}

          <button
            type="button"
            onClick={() => mutation.mutate()}
            disabled={mutation.isPending}
            className="flex min-h-[44px] w-full items-center justify-center rounded-lg bg-[#0B4F8A] px-4 text-sm font-semibold text-white hover:bg-[#093E6D]"
          >
            {mutation.isPending ? "Recalculating via Backend Engine..." : "Run Hypothetical Simulation"}
          </button>
        </section>

        {/* Results + 3D Geospatial Twin */}
        <section className="space-y-4 lg:col-span-7">
          {activeLocationObj && (
            <Scenario3DMap
              centerLocation={activeLocationObj}
              allLocations={locations}
              riskIndex={simRes?.simulated.risk_index ?? null}
              riskCategory={simRes?.simulated.risk_category ?? "Moderate"}
              rainfallMm={rainfallMm}
              riverLevelM={riverLevel}
              windSpeedKmh={windSpeed}
              windGustKmh={windGust}
              drainageCap={drainageCap}
              disasterType={disasterType}
            />
          )}

          {simRes && (
            <>
              <div className="surface-card p-4 sm:p-5">
                <div className="text-[11px] font-bold uppercase tracking-wider text-purple-800">
                  {simRes.hypothetical_label}
                </div>
                <div className="mt-3 grid gap-3 sm:grid-cols-3">
                  <div className="rounded-lg border border-[var(--border-hairline)] bg-[var(--bg-subtle)] p-3">
                    <div className="text-xs text-[var(--text-secondary)]">Baseline (Latest Data)</div>
                    <div className="mt-1.5">
                      <RiskBadge category={simRes.baseline.risk_category} score={simRes.baseline.risk_index} />
                    </div>
                  </div>
                  <div className="rounded-lg border border-purple-200 bg-purple-50 p-3">
                    <div className="text-xs text-purple-900">Hypothetical Scenario</div>
                    <div className="mt-1.5">
                      <RiskBadge category={simRes.simulated.risk_category} score={simRes.simulated.risk_index} />
                    </div>
                  </div>
                  <div className="rounded-lg border border-[var(--border-hairline)] p-3">
                    <div className="text-xs text-[var(--text-secondary)]">Change in Risk Index</div>
                    <div className="font-mono-data mt-1 text-2xl font-bold text-[var(--text-primary)]">
                      {simRes.delta_risk_index !== null
                        ? `${simRes.delta_risk_index >= 0 ? "+" : ""}${simRes.delta_risk_index}`
                        : "N/A"}
                    </div>
                  </div>
                </div>

                {simRes.unrealistic_flags.length > 0 && (
                  <div className="mt-3 rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
                    <div className="flex items-center gap-1.5 font-bold">
                      <AlertTriangle className="h-4 w-4 shrink-0" />
                      <span>Out-of-Distribution / Scenario Warnings</span>
                    </div>
                    <ul className="mt-1 space-y-1">
                      {simRes.unrealistic_flags.map((f, i) => (
                        <li key={i}>• {f}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>

              <ExplanationPanel assessment={simRes.simulated} />
            </>
          )}
        </section>
      </div>
    </div>
  );
}

export default function SimulatorPage() {
  return (
    <Suspense fallback={<div className="surface-card p-6 text-sm">Loading simulator...</div>}>
      <SimulatorContent />
    </Suspense>
  );
}
