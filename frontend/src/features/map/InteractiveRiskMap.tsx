"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import type { LocationItem } from "@/types/api";

interface MapPoint {
  location: LocationItem;
  risk_index: number | null;
  risk_category: string;
}

const CATEGORY_COLORS: Record<string, string> = {
  Critical: "#B91C1C",
  High: "#C2410C",
  Moderate: "#B45309",
  Low: "#15803D",
  Unknown: "#64748B",
};

function createHexPolygon(lat: number, lon: number, radiusKm = 18): [number, number][] {
  const coords: [number, number][] = [];
  const dLat = radiusKm / 111.32;
  const dLon = radiusKm / (111.32 * Math.cos((lat * Math.PI) / 180));
  for (let i = 0; i <= 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    coords.push([lon + dLon * Math.cos(a), lat + dLat * Math.sin(a)]);
  }
  return coords;
}

export function InteractiveRiskMap({
  points,
  selectedId,
  onSelect,
  mode3d = true,
}: {
  points: MapPoint[];
  selectedId: string;
  onSelect: (id: string) => void;
  mode3d?: boolean;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<{
    easeTo: (opts: Record<string, unknown>) => void;
    getSource: (id: string) => { setData: (d: unknown) => void } | undefined;
    remove: () => void;
  } | null>(null);
  const [mapFailed, setMapFailed] = useState(false);

  const columnsGeoJson = useMemo(
    () => ({
      type: "FeatureCollection",
      features: points.map((pt) => ({
        type: "Feature",
        properties: {
          location_id: pt.location.location_id,
          color: CATEGORY_COLORS[pt.risk_category] || CATEGORY_COLORS.Unknown,
          height: pt.risk_index !== null ? Math.max(8000, pt.risk_index * 2400) : 5000,
        },
        geometry: {
          type: "Polygon",
          coordinates: [createHexPolygon(pt.location.latitude, pt.location.longitude, 20)],
        },
      })),
    }),
    [points]
  );

  useEffect(() => {
    if (!containerRef.current || points.length === 0) return;

    let mapInstance: typeof mapRef.current = null;
    let cancelled = false;

    async function initMap() {
      try {
        const maplibregl = (await import("maplibre-gl")).default;
        if (cancelled || !containerRef.current) return;

        const mapTilerKey = process.env.NEXT_PUBLIC_MAPTILER_API_KEY;
        const styleSpec = mapTilerKey
          ? `https://api.maptiler.com/maps/positron/style.json?key=${mapTilerKey}`
          : {
              version: 8 as const,
              sources: {
                osm: {
                  type: "raster" as const,
                  tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
                  tileSize: 256,
                  attribution: "© OpenStreetMap contributors",
                },
              },
              layers: [{ id: "osm-light", type: "raster" as const, source: "osm" }],
            };

        const map = new maplibregl.Map({
          container: containerRef.current,
          style: styleSpec,
          center: [82.5, 19.5],
          zoom: 4.4,
          pitch: mode3d ? 48 : 0,
          bearing: mode3d ? -12 : 0,
        });
        map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), "top-right");

        map.on("load", () => {
          map.addSource("risk-columns-3d", {
            type: "geojson",
            data: columnsGeoJson as unknown as GeoJSON.GeoJSON,
          });
          map.addLayer({
            id: "risk-columns-extrusion",
            type: "fill-extrusion",
            source: "risk-columns-3d",
            paint: {
              "fill-extrusion-color": ["get", "color"],
              "fill-extrusion-height": ["get", "height"],
              "fill-extrusion-base": 0,
              "fill-extrusion-opacity": mode3d ? 0.72 : 0.35,
            },
          });
        });

        points.forEach((pt) => {
          const el = document.createElement("button");
          el.type = "button";
          el.setAttribute(
            "aria-label",
            `${pt.location.location_name}: ${pt.risk_category} (${pt.risk_index ?? "N/A"})`
          );
          const color = CATEGORY_COLORS[pt.risk_category] || CATEGORY_COLORS.Unknown;
          const isSelected = pt.location.location_id === selectedId;
          el.style.width = isSelected ? "22px" : "15px";
          el.style.height = isSelected ? "22px" : "15px";
          el.style.borderRadius = "9999px";
          el.style.backgroundColor = color;
          el.style.border = isSelected ? "3px solid #0F172A" : "2px solid #FFFFFF";
          el.style.boxShadow = "0 1px 4px rgba(15,23,42,0.35)";
          el.style.cursor = "pointer";
          el.onclick = () => onSelect(pt.location.location_id);

          new maplibregl.Marker({ element: el })
            .setLngLat([pt.location.longitude, pt.location.latitude])
            .addTo(map);
        });

        mapInstance = map as unknown as typeof mapRef.current;
        mapRef.current = mapInstance;
      } catch {
        setMapFailed(true);
      }
    }

    initMap();
    return () => {
      cancelled = true;
      mapInstance?.remove();
      mapRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [points.length, selectedId]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    try {
      const src = map.getSource("risk-columns-3d");
      if (src) src.setData(columnsGeoJson);
      map.easeTo({ pitch: mode3d ? 48 : 0, bearing: mode3d ? -12 : 0, duration: 500 });
    } catch {
      // ignore if loading
    }
  }, [mode3d, columnsGeoJson]);

  if (mapFailed) {
    return (
      <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
        <p className="mb-2 text-xs font-semibold text-slate-700">
          Accessible Geospatial Coordinate View (Map Tiles Fallback)
        </p>
        <svg viewBox="0 0 400 320" className="h-72 w-full rounded-lg border border-slate-200 bg-white">
          {points.map((pt) => {
            const x = ((pt.location.longitude - 68) / 30) * 360 + 20;
            const y = ((34 - pt.location.latitude) / 28) * 280 + 20;
            const color = CATEGORY_COLORS[pt.risk_category] || CATEGORY_COLORS.Unknown;
            return (
              <g
                key={pt.location.location_id}
                onClick={() => onSelect(pt.location.location_id)}
                className="cursor-pointer"
              >
                <circle
                  cx={x}
                  cy={y}
                  r={pt.location.location_id === selectedId ? 8 : 5.5}
                  fill={color}
                  stroke="#0F172A"
                  strokeWidth={pt.location.location_id === selectedId ? 2 : 0.7}
                />
                <text x={x + 8} y={y + 3} fontSize="8" fill="#0F172A">
                  {pt.location.location_name.split(" ")[0]}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    );
  }

  return (
    <div
      ref={containerRef}
      className="h-[360px] w-full overflow-hidden rounded-xl border border-[var(--border-hairline)] sm:h-[460px]"
      aria-label="Interactive India 3D disaster risk map"
    />
  );
}
