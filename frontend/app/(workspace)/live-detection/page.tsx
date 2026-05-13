"use client";

import { useEffect, useState } from "react";

import { SectionCard } from "@/components/section-card";
import { apiFetch, getApiBaseUrl } from "@/lib/api";
import { useAuth } from "@/providers/auth-provider";

export default function LiveDetectionPage() {
  const { token } = useAuth();
  const [jobId, setJobId] = useState<string | null>(null);
  const [status, setStatus] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    if (!jobId || !token) return;
    const handle = window.setInterval(() => {
      apiFetch<Record<string, unknown>>(`/predict/video/live/${jobId}`, {}, token)
        .then(setStatus)
        .catch(console.error);
    }, 2000);
    return () => window.clearInterval(handle);
  }, [jobId, token]);

  async function submitVideo(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    const file = formData.get("file");
    if (!(file instanceof File)) return;
    const payload = new FormData();
    payload.append("file", file);
    payload.append("frame_skip", String(formData.get("frame_skip") || 3));
    payload.append("confidence_threshold", String(formData.get("confidence_threshold") || 0.25));
    const response = await fetch(`${getApiBaseUrl()}/api/predict/video/live`, {
      method: "POST",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: payload
    });
    const body = await response.json();
    setJobId(body.job_id);
  }

  async function refreshStatus() {
    if (!jobId || !token) return;
    const payload = await apiFetch<Record<string, unknown>>(`/predict/video/live/${jobId}`, {}, token);
    setStatus(payload);
  }

  return (
    <SectionCard title="Live Detection" eyebrow="Immediate Video Processing" action={<button className="rounded-2xl border border-ink/10 px-4 py-2 text-sm font-semibold text-ink" onClick={refreshStatus}>Refresh Status</button>}>
      <form className="grid gap-4 lg:grid-cols-3" onSubmit={submitVideo}>
        <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3 lg:col-span-3" name="file" type="file" accept="video/*" required />
        <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="confidence_threshold" defaultValue="0.25" placeholder="Confidence Threshold" />
        <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="frame_skip" defaultValue="3" placeholder="Frame Skip" />
        <button className="rounded-2xl bg-ink px-5 py-3 text-sm font-semibold text-paper" type="submit">
          Start Live Job
        </button>
      </form>
      {jobId ? <p className="mt-4 text-sm text-slate">Job ID: {jobId}</p> : null}
      {status ? <pre className="mt-5 overflow-x-auto rounded-3xl bg-ink p-5 text-xs text-paper">{JSON.stringify(status, null, 2)}</pre> : null}
    </SectionCard>
  );
}
