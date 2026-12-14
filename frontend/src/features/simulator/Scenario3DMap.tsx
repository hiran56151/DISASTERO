"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import { Box, Compass, Layers, RotateCcw, RotateCw } from "lucide-react";
import type { LocationItem } from "@/types/api";

interface Scenario3DMapProps {
  centerLocation: LocationItem;
  allLocations: LocationItem[];
  riskIndex: number | null;
  riskCategory: string;
  rainfallMm: number;
  riverLevelM: number;
  windSpeedKmh: number;
  windGustKmh: number;
  drainageCap: number;
  disasterType: string;
}

const RISK_HEX: Record<string, string> = {
  Critical: "#B91C1C",
  High: "#C2410C",
  Moderate: "#B45309",
  Low: "#15803D",
  Unknown: "#64748B",
};

function makeCirclePoly(lat: number, lon: number, radiusKm: number, sides = 32): [number, number][] {
  const coords: [number, number][] = [];
  const dLat = radiusKm / 111.32;
  const dLon = radiusKm / (111.32 * Math.cos((lat * Math.PI) / 180));
  for (let i = 0; i <= sides; i++) {
    const angle = (i / sides) * Math.PI * 2;
    coords.push([lon + dLon * Math.cos(angle), lat + dLat * Math.sin(angle)]);
  }
  return coords;
}

export function Scenario3DMap({
  centerLocation,
  allLocations,
  riskIndex,
  riskCategory,
  rainfallMm,
  riverLevelM,
  windSpeedKmh,
  windGustKmh,
  drainageCap,
  disasterType,
}: Scenario3DMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<{
    setPitch: (p: number) => void;
    getBearing: () => number;
    easeTo: (opts: Record<string, unknown>) => void;
    getSource: (id: string) => { setData: (d: unknown) => void } | undefined;
    remove: () => void;
  } | null>(null);

  const [pitch3d, setPitch3d] = useState(56);
  const [bearing, setBearing] = useState(-24);
  const [showFloodLayer, setShowFloodLayer] = useState(true);
  const [showWindLayer, setShowWindLayer] = useState(true);
  const [showTowers, setShowTowers] = useState(true);
  const [webglFallback, setWebglFallback] = useState(false);

  // Derived physical volumetric indicators (strictly hypothetical visualization scaling)
  const floodDepthMeters = useMemo(() => {
    const rainFactor = rainfallMm / 120;
    const riverFactor = Math.max(0, riverLevelM - 2.8) * 0.42;
    const drainPenalty = 1.25 - drainageCap;
    const elevMitigation = Math.max(0.35, 1.0 - (centerLocation.elevation_m || 15) / 600);
    return Number(Math.max(0.1, (rainFactor + riverFactor) * drainPenalty * elevMitigation).toFixed(2));
  }, [rainfallMm, riverLevelM, drainageCap, centerLocation.elevation_m]);

  const geojsonData = useMemo(() => {
    const features: Array<Record<string, unknown>> = [];
    const lat = centerLocation.latitude;
    const lon = centerLocation.longitude;

    // 1. Hypothetical Flood Basin Volume (outer basin + inner core)
    if (showFloodLayer && (disasterType === "flood" || rainfallMm >= 40)) {
      const basinRadiusKm = Math.min(28, 6 + rainfallMm / 25);
      const floodHeightMeters = Math.min(9500, floodDepthMeters * 1400);
      features.push({
        type: "Feature",
        properties: {
          layerKind: "flood_basin",
          color: "#0284C7",
          height: floodHeightMeters * 0.55,
          base: 0,
        },
        geometry: {
          type: "Polygon",
          coordinates: [makeCirclePoly(lat, lon, basinRadiusKm, 36)],
        },
      });
      features.push({
        type: "Feature",
        properties: {
          layerKind: "flood_core",
          color: "#0369A1",
          height: floodHeightMeters,
          base: 0,
        },
        geometry: {
          type: "Polygon",
          coordinates: [makeCirclePoly(lat, lon, basinRadiusKm * 0.45, 32)],
        },
      });
    }

    // 2. Hypothetical Cyclone / Wind Gust Envelope
    if (showWindLayer && (disasterType === "cyclone" || windSpeedKmh >= 45)) {
      const windRadiusKm = Math.min(48, 10 + windSpeedKmh / 6);
      const windHeight = Math.min(11000, windGustKmh * 36);
      features.push({
        type: "Feature",
        properties: {
          layerKind: "wind_outer",
          color: "#D97706",
          height: windHeight * 0.38,
          base: 0,
        },
        geometry: {
          type: "Polygon",
          coordinates: [makeCirclePoly(lat, lon, windRadiusKm, 36)],
        },
      });
      features.push({
        type: "Feature",
        properties: {
          layerKind: "wind_inner",
          color: "#C2410C",
          height: windHeight * 0.72,
          base: 0,
        },
        geometry: {
          type: "Polygon",
          coordinates: [makeCirclePoly(lat, lon, windRadiusKm * 0.42, 28)],
        },
      });
    }

    // 3. Target + Neighboring Regional 3D Risk Index Towers
    if (showTowers) {
      const activeScore = riskIndex ?? 35;
      features.push({
        type: "Feature",
        properties: {
          layerKind: "target_tower",
          color: RISK_HEX[riskCategory] || RISK_HEX.Moderate,
          height: Math.max(1200, activeScore * 165),
          base: 0,
        },
        geometry: {
          type: "Polygon",
          coordinates: [makeCirclePoly(lat, lon, 2.8, 18)],
        },
      });

      // Regional context stations within ~3.5 deg
      allLocations
        .filter(
          (l) =>
            l.location_id !== centerLocation.location_id &&
            Math.abs(l.latitude - lat) < 3.5 &&
            Math.abs(l.longitude - lon) < 3.5
        )
        .slice(0, 8)
        .forEach((n) => {
          const baseH = Math.round((n.vulnerability_index || 0.65) * 6200);
          features.push({
            type: "Feature",
            properties: {
              layerKind: "neighbor_tower",
              color: "#64748B",
              height: baseH,
              base: 0,
            },
            geometry: {
              type: "Polygon",
              coordinates: [makeCirclePoly(n.latitude, n.longitude, 2.0, 14)],
            },
          });
        });
    }

    return { type: "FeatureCollection", features };
  }, [
    centerLocation,
    allLocations,
    riskIndex,
    riskCategory,
    rainfallMm,
    floodDepthMeters,
    windSpeedKmh,
    windGustKmh,
    disasterType,
    showFloodLayer,
    showWindLayer,
    showTowers,
  ]);

  // Initialize MapLibre GL JS 3D Scene
  useEffect(() => {
    if (!containerRef.current) return;
    let cancelled = false;
    let mapInstance: typeof mapRef.current = null;

    async function boot() {
      try {
        const maplibregl = (await import("maplibre-gl")).default;
        if (cancelled || !containerRef.current) return;

        const map = new maplibregl.Map({
          container: containerRef.current,
          style: {
            version: 8,
            sources: {
              osm: {
                type: "raster",
                tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
                tileSize: 256,
                attribution: "© OpenStreetMap contributors",
              },
            },
            layers: [{ id: "osm-light", type: "raster", source: "osm" }],
          },
          center: [centerLocation.longitude, centerLocation.latitude],
          zoom: 8.6,
          pitch: pitch3d,
          bearing,
        });

        map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), "top-right");

        map.on("load", () => {
          map.addSource("sim-3d", {
            type: "geojson",
            data: geojsonData as unknown as GeoJSON.GeoJSON,
          });
          map.addLayer({
            id: "sim-3d-extrusion",
            type: "fill-extrusion",
            source: "sim-3d",
            paint: {
              "fill-extrusion-color": ["get", "color"],
              "fill-extrusion-height": ["get", "height"],
              "fill-extrusion-base": ["get", "base"],
              "fill-extrusion-opacity": 0.62,
            },
          });
        });

        mapInstance = map as unknown as typeof mapRef.current;
        mapRef.current = mapInstance;
      } catch {
        setWebglFallback(true);
      }
    }

    boot();
    return () => {
      cancelled = true;
      mapInstance?.remove();
      mapRef.current = null;
    };
    // Re-init only when target location changes
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [centerLocation.location_id]);

  // Live reactive update of 3D GeoJSON & camera pitch/bearing without reloading map
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    try {
      const src = map.getSource("sim-3d");
      if (src) src.setData(geojsonData);
      map.easeTo({ pitch: pitch3d, bearing, duration: 450 });
    } catch {
      // ignore if map not ready yet
    }
  }, [geojsonData, pitch3d, bearing]);

  return (
    <div className="surface-card overflow-hidden">
      {/* 3D Control Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border-hairline)] bg-[var(--bg-subtle)] px-3.5 py-2.5 text-xs">
        <div className="flex items-center gap-2 font-bold text-[var(--text-primary)]">
          <Box className="h-4 w-4 text-[#0B4F8A]" aria-hidden="true" />
          <span>3D Geospatial Scenario Twin (Hypothetical)</span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => setPitch3d((p) => (p > 10 ? 0 : 56))}
            className="inline-flex min-h-[34px] items-center gap-1 rounded-md border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2.5 font-medium hover:bg-sky-50"
          >
            <Compass className="h-3.5 w-3.5" />
            <span>{pitch3d > 10 ? "2D Plan" : "3D Tilt"}</span>
          </button>
          <button
            type="button"
            aria-label="Rotate 3D view left"
            onClick={() => setBearing((b) => b - 35)}
            className="inline-flex min-h-[34px] items-center rounded-md border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 hover:bg-sky-50"
          >
            <RotateCcw className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            aria-label="Rotate 3D view right"
            onClick={() => setBearing((b) => b + 35)}
            className="inline-flex min-h-[34px] items-center rounded-md border border-[var(--border-strong)] bg-[var(--bg-surface)] px-2 hover:bg-sky-50"
          >
            <RotateCw className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Layer Toggles & Physical Proxy Readout */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border-hairline)] px-3.5 py-2 text-[11px]">
        <div className="flex flex-wrap items-center gap-3">
          <span className="inline-flex items-center gap-1 font-semibold text-[var(--text-secondary)]">
            <Layers className="h-3.5 w-3.5" /> Layers:
          </span>
          <label className="flex cursor-pointer items-center gap-1">
            <input type="checkbox" checked={showTowers} onChange={(e) => setShowTowers(e.target.checked)} />
            <span>3D Risk Towers</span>
          </label>
          <label className="flex cursor-pointer items-center gap-1">
            <input type="checkbox" checked={showFloodLayer} onChange={(e) => setShowFloodLayer(e.target.checked)} />
            <span>Flood Depth Volume</span>
          </label>
          <label className="flex cursor-pointer items-center gap-1">
            <input type="checkbox" checked={showWindLayer} onChange={(e) => setShowWindLayer(e.target.checked)} />
            <span>Wind Gust Envelope</span>
          </label>
        </div>
        <span className="font-mono-data font-semibold text-[#0B4F8A]">
          Hypothetical Runoff/Depth Proxy: ~{floodDepthMeters} m · Wind: {windSpeedKmh} km/h
        </span>
      </div>

      {/* Interactive 3D Map Canvas OR Accessible Isometric SVG Cross-Section Fallback */}
      {webglFallback ? (
        <div className="bg-slate-50 p-4">
          <p className="mb-2 text-xs font-semibold text-slate-700">
            Isometric 3D Terrain & Flood-Depth Cross-Section (WebGL Fallback)
          </p>
          <svg viewBox="0 0 420 210" className="h-60 w-full rounded-lg border border-slate-200 bg-white">
            {/* Isometric terrain base */}
            <polygon points="40,145 210,185 380,145 210,105" fill="#E2E8F0" stroke="#94A3B8" strokeWidth="1" />
            {/* Simulated flood volume */}
            <polygon
              points={`75,140 210,172 345,140 210,108`}
              fill="#0284C7"
              fillOpacity={Math.min(0.75, 0.25 + floodDepthMeters / 8)}
            />
            {/* Simulated 3D Risk Index Column */}
            <rect
              x="192"
              y={145 - Math.min(115, (riskIndex || 40) * 1.1)}
              width="36"
              height={Math.min(115, (riskIndex || 40) * 1.1)}
              fill={RISK_HEX[riskCategory] || "#0B4F8A"}
              rx="4"
            />
            <text x="210" y="198" textAnchor="middle" fontSize="10" fill="#0F172A">
              {centerLocation.location_name} — Risk {riskIndex ?? "N/A"} | Water Proxy {floodDepthMeters}m
            </text>
          </svg>
        </div>
      ) : (
        <div
          ref={containerRef}
          className="h-[320px] w-full sm:h-[380px]"
          aria-label="3D Geospatial Scenario Twin"
        />
      )}

      <div className="border-t border-[var(--border-hairline)] bg-purple-50 px-3.5 py-2 text-[11px] text-purple-950">
        <strong>3D Scenario Disclaimer:</strong> Extruded water volumes and wind envelopes are proportional
        hypothetical visualizations for planning—never use as a parcel-level flood depth or evacuation map.
      </div>
    </div>
  );
}
