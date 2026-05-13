"use client";

import type { ReactNode } from "react";
import { useEffect, useMemo, useState } from "react";

import { MetricCard } from "@/components/metric-card";
import { SectionCard } from "@/components/section-card";
import { apiFetch } from "@/lib/api";
import {
  DetectionOverTimePoint,
  MonitoringAnalytics,
} from "@/lib/types";
import { useAuth } from "@/providers/auth-provider";

function ChartShell({
  title,
  eyebrow,
  children,
}: {
  title: string;
  eyebrow: string;
  children: ReactNode;
}) {
  return (
    <div className="rounded-[28px] bg-white/80 p-5 shadow-soft">
      <p className="text-xs uppercase tracking-[0.22em] text-slate">{eyebrow}</p>
      <h3 className="mt-2 text-xl font-semibold text-ink">{title}</h3>
      <div className="mt-5">{children}</div>
    </div>
  );
}

function EmptyState({ message }: { message: string }) {
  return (
    <div className="rounded-[24px] border border-dashed border-slate/20 bg-mist/50 px-5 py-12 text-center text-sm text-slate">
      {message}
    </div>
  );
}

function MiniBarChart({
  points,
  colorClass,
  valueKey,
  labelKey,
}: {
  points: Record<string, string | number>[];
  colorClass: string;
  valueKey: string;
  labelKey: string;
}) {
  const maxValue = Math.max(...points.map((point) => Number(point[valueKey] || 0)), 1);

  return (
    <div className="space-y-4">
      {points.map((point, index) => {
        const value = Number(point[valueKey] || 0);
        const label = String(point[labelKey] || `Item ${index + 1}`);
        return (
          <div key={`${label}-${index}`}>
            <div className="mb-2 flex items-center justify-between gap-3 text-sm">
              <span className="truncate font-medium text-ink">{label}</span>
              <span className="text-slate">{value}</span>
            </div>
            <div className="h-3 overflow-hidden rounded-full bg-mist">
              <div className={`h-full rounded-full ${colorClass}`} style={{ width: `${(value / maxValue) * 100}%` }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}

function TimelineChart({ points }: { points: DetectionOverTimePoint[] }) {
  const maxValue = Math.max(...points.map((point) => point.pothole_count), 1);

  return (
    <div className="space-y-4">
      {points.map((point) => (
        <div key={point.date} className="rounded-[22px] bg-mist/70 p-4">
          <div className="flex items-center justify-between gap-3">
            <span className="text-sm font-medium text-ink">{point.date}</span>
            <span className="text-sm text-slate">{point.pothole_count} potholes</span>
          </div>
          <div className="mt-3 h-3 overflow-hidden rounded-full bg-white">
            <div
              className="h-full rounded-full bg-gradient-to-r from-moss via-amber to-ember"
              style={{ width: `${(point.pothole_count / maxValue) * 100}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

export default function DashboardPage() {
  const { token } = useAuth();
  const [analytics, setAnalytics] = useState<MonitoringAnalytics | null>(null);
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

    apiFetch<MonitoringAnalytics>("/monitoring/analytics", {}, token)
      .then((payload) => {
        if (!active) return;
        setAnalytics(payload);
      })
      .catch((requestError) => {
        if (!active) return;
        setError(requestError instanceof Error ? requestError.message : "Unable to load analytics dashboard.");
      })
      .finally(() => {
        if (!active) return;
        setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [token]);

  const hasData = useMemo(() => {
    if (!analytics) return false;
    return analytics.total_detections > 0 || analytics.images_processed > 0 || analytics.videos_processed > 0;
  }, [analytics]);

  if (loading) {
    return (
      <div className="space-y-6">
        <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 8 }).map((_, index) => (
            <div key={index} className="mesh-card h-36 animate-pulse rounded-3xl border border-white/60 p-5 shadow-soft" />
          ))}
        </section>
        <SectionCard title="Analytics Dashboard" eyebrow="Monitoring">
          <EmptyState message="Loading analytics, severity patterns, and repair workflow signals..." />
        </SectionCard>
      </div>
    );
  }

  if (error) {
    return (
      <SectionCard title="Analytics Dashboard" eyebrow="Monitoring">
        <div className="rounded-[24px] border border-rose-200 bg-rose-50 px-5 py-10 text-center text-sm text-rose-700">
          {error}
        </div>
      </SectionCard>
    );
  }

  if (!token) {
    return (
      <SectionCard title="Analytics Dashboard" eyebrow="Monitoring">
        <EmptyState message="Sign in to unlock detection analytics and repair workflow insights." />
      </SectionCard>
    );
  }

  if (!analytics || !hasData) {
    return (
      <SectionCard title="Analytics Dashboard" eyebrow="Monitoring">
        <EmptyState message="No analytics data yet. Run image or video detections to populate the dashboard." />
      </SectionCard>
    );
  }

  const severityDistribution = analytics.severity_distribution.filter((item) => item.count > 0);
  const detectionsOverTime = analytics.detections_over_time;
  const roadwisePotholes = analytics.roadwise_potholes.filter((item) => item.pothole_count > 0);
  const repairStatusDistribution = analytics.repair_status_distribution.filter((item) => item.count > 0);

  return (
    <div className="space-y-6">
      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Total Detections" value={analytics.total_detections} note="Summed across image and video analyses" />
        <MetricCard label="High Severity" value={analytics.high_severity} note="High-risk potholes currently recorded" />
        <MetricCard label="Medium Severity" value={analytics.medium_severity} note="Moderate road damage observations" />
        <MetricCard label="Low Severity" value={analytics.low_severity} note="Lower impact pothole records" />
        <MetricCard label="Critical Severity" value={analytics.critical_severity} note="High severity and not yet closed out" />
        <MetricCard label="Average Confidence" value={`${(analytics.average_confidence * 100).toFixed(1)}%`} note="Model certainty across all runs" />
        <MetricCard label="Videos Processed" value={analytics.videos_processed} note="Uploaded footage reviewed by the model" />
        <MetricCard label="Images Processed" value={analytics.images_processed} note="Surface snapshots analyzed by the model" />
      </section>

      <SectionCard
        title="Detection Analytics"
        eyebrow="Operations Pulse"
        action={
          <div className="rounded-2xl bg-gradient-to-r from-moss/15 to-amber/15 px-4 py-2 text-right">
            <p className="text-xs uppercase tracking-[0.22em] text-slate">Dashboard State</p>
            <p className="text-sm font-semibold text-ink">Live from backend APIs</p>
          </div>
        }
      >
        <div className="grid gap-5 xl:grid-cols-2">
          <ChartShell title="Severity Distribution" eyebrow="Risk Mix">
            {severityDistribution.length ? (
              <MiniBarChart
                colorClass="bg-gradient-to-r from-rose-500 via-amber to-emerald-500"
                points={severityDistribution as Record<string, string | number>[]}
                valueKey="count"
                labelKey="severity"
              />
            ) : (
              <EmptyState message="Severity distribution will appear after detections are recorded." />
            )}
          </ChartShell>

          <ChartShell title="Detections Over Time" eyebrow="Trend Line">
            {detectionsOverTime.length ? (
              <TimelineChart points={detectionsOverTime} />
            ) : (
              <EmptyState message="Time-based detection trends will appear once the system has historical data." />
            )}
          </ChartShell>

          <ChartShell title="Road-wise Pothole Count" eyebrow="Hotspots">
            {roadwisePotholes.length ? (
              <MiniBarChart
                colorClass="bg-gradient-to-r from-ink via-moss to-amber"
                points={roadwisePotholes as Record<string, string | number>[]}
                valueKey="pothole_count"
                labelKey="road_name"
              />
            ) : (
              <EmptyState message="Add road names during upload to unlock hotspot analytics." />
            )}
          </ChartShell>

          <ChartShell title="Repair Status Distribution" eyebrow="Workflow Health">
            {repairStatusDistribution.length ? (
              <MiniBarChart
                colorClass="bg-gradient-to-r from-sky-500 via-moss to-amber"
                points={repairStatusDistribution as Record<string, string | number>[]}
                valueKey="count"
                labelKey="status"
              />
            ) : (
              <EmptyState message="Repair workflow activity will appear once statuses are updated on detections." />
            )}
          </ChartShell>
        </div>
      </SectionCard>
    </div>
  );
}
