"use client";

import "leaflet/dist/leaflet.css";
import "leaflet.markercluster";

import { useEffect, useMemo } from "react";
import { renderToString } from "react-dom/server";
import { MapContainer, TileLayer, useMap } from "react-leaflet";
import L from "leaflet";

import { GeoFeature } from "@/lib/types";

type FeatureProps = {
  id?: number;
  project_id?: number | null;
  severity?: string;
  confidence?: number;
  road_name?: string | null;
  timestamp?: string;
  repair_status?: string | null;
  image_url?: string | null;
  file_name?: string;
  city?: string | null;
  state?: string | null;
};

function severityColor(severity?: string) {
  if (severity === "High") return "#dc5d48";
  if (severity === "Medium") return "#d89d2a";
  if (severity === "Low") return "#2f7a68";
  return "#607d8b";
}

function markerSize(severity?: string) {
  if (severity === "High") return 26;
  if (severity === "Medium") return 22;
  if (severity === "Low") return 18;
  return 16;
}

function formatMediaUrl(path?: string | null) {
  if (!path) return "";
  const normalized = path.replaceAll("\\", "/");
  if (normalized.startsWith("http://") || normalized.startsWith("https://")) return normalized;
  const base = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
  return `${base}/${normalized.replace(/^\/+/, "")}`;
}

function formatTimestamp(value?: string) {
  if (!value) return "—";
  return new Date(value).toLocaleString();
}

function popupHtml(properties: FeatureProps) {
  const imageUrl = formatMediaUrl(properties.image_url);
  const confidence =
    typeof properties.confidence === "number" ? `${(properties.confidence * 100).toFixed(1)}%` : "—";

  return renderToString(
    <div className="space-y-3">
      <div>
        <p className="text-[11px] uppercase tracking-[0.2em] text-slate-500">Pothole Detection</p>
        <h3 className="mt-1 text-base font-semibold text-slate-900">
          {properties.road_name || properties.file_name || "Road detection"}
        </h3>
      </div>

      {imageUrl ? (
        <div
          style={{
            height: 160,
            borderRadius: 16,
            backgroundImage: `url(${imageUrl})`,
            backgroundSize: "cover",
            backgroundPosition: "center",
          }}
        />
      ) : null}

      <div className="grid gap-2 text-sm text-slate-700">
        <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
          <span>Severity</span>
          <strong>{properties.severity || "—"}</strong>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
          <span>Confidence</span>
          <strong>{confidence}</strong>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
          <span>Road</span>
          <strong>{properties.road_name || "Unknown road"}</strong>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
          <span>Timestamp</span>
          <strong>{formatTimestamp(properties.timestamp)}</strong>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
          <span>Repair Status</span>
          <strong>{properties.repair_status || "detected"}</strong>
        </div>
      </div>

      {(properties.city || properties.state) ? (
        <p className="text-xs text-slate-500">{[properties.city, properties.state].filter(Boolean).join(", ")}</p>
      ) : null}
    </div>,
  );
}

function ClusterLayer({ features }: { features: GeoFeature[] }) {
  const map = useMap();

  useEffect(() => {
    const clusterFactory = (L as typeof L & { markerClusterGroup: (options?: object) => L.LayerGroup }).markerClusterGroup;
    const clusterGroup = clusterFactory({
      showCoverageOnHover: false,
      spiderfyOnMaxZoom: true,
      maxClusterRadius: 45,
    });

    features.forEach((feature) => {
      const [lng, lat] = feature.geometry.coordinates;
      const properties = feature.properties as FeatureProps;
      const size = markerSize(properties.severity);
      const color = severityColor(properties.severity);

      const icon = L.divIcon({
        className: "pothole-marker-wrapper",
        html: `
          <div style="
            width:${size}px;
            height:${size}px;
            border-radius:9999px;
            background:${color};
            border:2px solid #ffffff;
            box-shadow:0 8px 18px rgba(19,34,56,0.18);
          "></div>
        `,
        iconSize: [size, size],
        iconAnchor: [size / 2, size / 2],
      });

      const marker = L.marker([lat, lng], { icon });
      marker.bindPopup(popupHtml(properties), { minWidth: 280 });
      clusterGroup.addLayer(marker);
    });

    map.addLayer(clusterGroup);
    return () => {
      map.removeLayer(clusterGroup);
    };
  }, [features, map]);

  return null;
}

export function MapCanvas({ features }: { features: GeoFeature[] }) {
  const center = useMemo<[number, number]>(() => {
    if (!features.length) return [20.5937, 78.9629];
    const latSum = features.reduce((sum, feature) => sum + feature.geometry.coordinates[1], 0);
    const lonSum = features.reduce((sum, feature) => sum + feature.geometry.coordinates[0], 0);
    return [latSum / features.length, lonSum / features.length];
  }, [features]);

  if (!features.length) {
    return <div className="rounded-3xl border border-dashed border-slate/30 p-10 text-center text-slate">No mapped detections yet.</div>;
  }

  return (
    <div className="overflow-hidden rounded-[28px] border border-white/60 shadow-soft">
      <MapContainer center={center} className="h-[560px] w-full" scrollWheelZoom zoom={12}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <ClusterLayer features={features} />
      </MapContainer>
    </div>
  );
}
