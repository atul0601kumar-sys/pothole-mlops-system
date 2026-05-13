"use client";

import dynamic from "next/dynamic";
import { useEffect, useMemo, useState } from "react";

import { MetricCard } from "@/components/metric-card";
import { SectionCard } from "@/components/section-card";
import { apiFetch } from "@/lib/api";
import { GeoJsonCollection, Project } from "@/lib/types";
import { useAuth } from "@/providers/auth-provider";

const MapCanvas = dynamic(() => import("@/components/map-canvas").then((module) => module.MapCanvas), {
  ssr: false,
  loading: () => <div className="rounded-[28px] bg-white/70 px-5 py-24 text-center text-sm text-slate">Loading map canvas…</div>,
});

export default function MapPage() {
  const { token, loading: authLoading } = useAuth();
  const [collection, setCollection] = useState<GeoJsonCollection | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [severityFilter, setSeverityFilter] = useState("");
  const [projectFilter, setProjectFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }

    let active = true;
    setLoading(true);
    setError(null);

    Promise.all([
      apiFetch<GeoJsonCollection>("/api/map/detections", {}, token),
      apiFetch<Project[]>("/api/projects", {}, token).catch(() => []),
    ])
      .then(([geojson, projectPayload]) => {
        if (!active) return;
        setCollection(geojson);
        setProjects(projectPayload);
      })
      .catch((requestError) => {
        if (!active) return;
        setError(requestError instanceof Error ? requestError.message : "Unable to load map detections.");
      })
      .finally(() => {
        if (!active) return;
        setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [token]);

  const filteredFeatures = useMemo(() => {
    const features = collection?.features ?? [];
    return features.filter((feature) => {
      const matchesSeverity = !severityFilter || feature.properties.severity === severityFilter;
      const matchesProject = !projectFilter || String(feature.properties.project_id ?? "") === projectFilter;
      return matchesSeverity && matchesProject;
    });
  }, [collection, projectFilter, severityFilter]);

  const duplicateCount = filteredFeatures.filter((feature) => Boolean(feature.properties.is_duplicate_location)).length;
  const highSeverityCount = filteredFeatures.filter((feature) => feature.properties.severity === "High").length;

  if (authLoading) {
    return (
      <SectionCard title="Detection Map" eyebrow="Location Intelligence">
        <div className="rounded-[24px] bg-white/70 px-5 py-20 text-center text-sm text-slate">Loading your location workspace…</div>
      </SectionCard>
    );
  }

  if (!token) {
    return (
      <SectionCard title="Detection Map" eyebrow="Location Intelligence">
        <div className="rounded-[24px] border border-dashed border-slate/20 bg-white/70 px-5 py-20 text-center text-sm text-slate">
          Sign in to view mapped detections and clustered severity hotspots.
        </div>
      </SectionCard>
    );
  }

  return (
    <div className="space-y-6">
      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Mapped Detections" value={filteredFeatures.length} note="Geo-located records on the active view" />
        <MetricCard label="High Severity" value={highSeverityCount} note="Critical map points needing attention" />
        <MetricCard label="Duplicates" value={duplicateCount} note="Possible location overlaps from backend grouping" />
        <MetricCard label="Projects in View" value={new Set(filteredFeatures.map((feature) => feature.properties.project_id).filter(Boolean)).size} note="Project-linked map markers" />
      </section>

      <SectionCard
        title="Detection Map"
        eyebrow="Location Intelligence"
        action={
          <div className="rounded-2xl bg-gradient-to-r from-moss/15 to-amber/15 px-4 py-2 text-right">
            <p className="text-xs uppercase tracking-[0.22em] text-slate">Map Stack</p>
            <p className="text-sm font-semibold text-ink">Leaflet + Marker Clustering</p>
          </div>
        }
      >
        <div className="space-y-6">
          <div className="grid gap-4 rounded-[28px] bg-white/75 p-5 md:grid-cols-2 xl:grid-cols-[0.9fr_0.9fr_0.7fr]">
            <select
              className="rounded-2xl border border-slate/20 bg-white px-4 py-3 text-sm text-ink"
              value={severityFilter}
              onChange={(event) => setSeverityFilter(event.target.value)}
            >
              <option value="">All Severity</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
              <option value="N/A">N/A</option>
            </select>

            <select
              className="rounded-2xl border border-slate/20 bg-white px-4 py-3 text-sm text-ink"
              value={projectFilter}
              onChange={(event) => setProjectFilter(event.target.value)}
            >
              <option value="">All Projects</option>
              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name}
                </option>
              ))}
            </select>

            <div className="rounded-2xl bg-mist px-4 py-3 text-sm text-slate">
              Click a cluster to zoom in, then open any marker popup for pothole details.
            </div>
          </div>

          {loading ? (
            <div className="rounded-[28px] bg-white/70 px-5 py-24 text-center text-sm text-slate">Loading map detections and projects…</div>
          ) : error ? (
            <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-4 text-sm text-rose-700">{error}</div>
          ) : filteredFeatures.length === 0 ? (
            <div className="rounded-[28px] border border-dashed border-slate/20 bg-white/70 px-5 py-24 text-center text-sm text-slate">
              No mapped detections match the current severity and project filters.
            </div>
          ) : (
            <MapCanvas features={filteredFeatures} />
          )}
        </div>
      </SectionCard>
    </div>
  );
}
