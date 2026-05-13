"use client";

import Image from "next/image";
import { useMemo, useState } from "react";

import { SectionCard } from "@/components/section-card";
import { getApiBaseUrl } from "@/lib/api";
import { useAuth } from "@/providers/auth-provider";

type KeyFrame = {
  frame_index: number;
  severity: string;
  path: string;
};

type SeveritySummary = {
  Low: number;
  Medium: number;
  High: number;
};

type VideoPredictionResult = {
  file_name: string;
  total_detections: number;
  total_unique_potholes: number;
  peak_potholes: number;
  frames_with_detections: number;
  average_confidence: number;
  processing_time: number;
  output_video_path: string;
  model_version: string;
  frames_processed: number;
  frame_skip: number;
  severity_summary: SeveritySummary;
  key_frames: KeyFrame[];
  location?: Record<string, unknown> | null;
  location_status?: string;
  location_source?: string;
  project_id?: number | null;
};

function formatMediaUrl(path?: string) {
  if (!path) return "";
  const normalized = path.replaceAll("\\", "/");
  if (normalized.startsWith("http://") || normalized.startsWith("https://")) return normalized;
  return `${getApiBaseUrl().replace(/\/+$/, "")}/${normalized.replace(/^\/+/, "")}`;
}

function dominantSeverity(summary?: SeveritySummary) {
  if (!summary) return "None";
  if (summary.High > 0) return "High";
  if (summary.Medium > 0) return "Medium";
  if (summary.Low > 0) return "Low";
  return "None";
}

function scoreSeverity(severity: string) {
  if (severity === "High") return 0.9;
  if (severity === "Medium") return 0.62;
  return 0.35;
}

function computeRiskScore(severity: string, confidence: number) {
  return Math.min(100, Math.round(scoreSeverity(severity) * 70 + confidence * 30));
}

function repairPriority(severity: string, riskScore: number) {
  if (severity === "High" || riskScore >= 80) return "Urgent";
  if (severity === "Medium" || riskScore >= 60) return "Scheduled";
  return "Routine";
}

export default function UploadVideoPage() {
  const { token } = useAuth();
  const [result, setResult] = useState<VideoPredictionResult | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [selectedFileName, setSelectedFileName] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [confidenceThreshold, setConfidenceThreshold] = useState(0.25);
  const [frameSkip, setFrameSkip] = useState(3);

  const outputVideoUrl = useMemo(() => formatMediaUrl(result?.output_video_path), [result]);
  const bestRiskScore = useMemo(() => {
    if (!result) return null;
    return computeRiskScore(dominantSeverity(result.severity_summary), result.average_confidence);
  }, [result]);
  const summaryRows = useMemo(
    () =>
      (["High", "Medium", "Low"] as const).map((severity) => ({
        severity,
        count: result?.severity_summary?.[severity] ?? 0,
      })),
    [result],
  );
  const keyFrames = useMemo(
    () =>
      (result?.key_frames ?? []).map((frame) => ({
        ...frame,
        url: formatMediaUrl(frame.path),
      })),
    [result],
  );

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setUploadProgress(0);
    setError(null);
    setMessage(null);
    setResult(null);

    const formData = new FormData(event.currentTarget);
    const file = formData.get("file");
    if (!(file instanceof File)) {
      setLoading(false);
      setError("Please choose a video before starting detection.");
      return;
    }

    const payload = new FormData();
    payload.append("file", file);
    payload.append("confidence_threshold", String(confidenceThreshold));
    payload.append("frame_skip", String(frameSkip));
    ["latitude", "longitude", "project_id"].forEach((key) => {
      const value = String(formData.get(key) || "").trim();
      if (value) payload.append(key, value);
    });

    try {
      const response = await new Promise<VideoPredictionResult>((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        xhr.open("POST", `${getApiBaseUrl()}/api/predict/video`);
        if (token) {
          xhr.setRequestHeader("Authorization", `Bearer ${token}`);
        }
        xhr.upload.onprogress = (progressEvent) => {
          if (progressEvent.lengthComputable) {
            setUploadProgress(Math.round((progressEvent.loaded / progressEvent.total) * 100));
          }
        };
        xhr.onload = () => {
          try {
            const body = JSON.parse(xhr.responseText || "{}") as VideoPredictionResult | { detail?: string };
            if (xhr.status >= 200 && xhr.status < 300) {
              resolve(body as VideoPredictionResult);
              return;
            }
            reject(new Error((body as { detail?: string }).detail || "Video detection failed."));
          } catch {
            reject(new Error("Video detection failed."));
          }
        };
        xhr.onerror = () => reject(new Error("Unable to reach the API server."));
        xhr.send(payload);
      });

      setResult(response);
      setUploadProgress(100);
      setMessage("Video detection complete.");
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Video detection failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <SectionCard
        title="Video Upload Detection"
        eyebrow="Field Intake"
        action={
          <div className="rounded-2xl bg-gradient-to-r from-moss/15 to-amber/15 px-4 py-2 text-right">
            <p className="text-xs uppercase tracking-[0.22em] text-slate">Model</p>
            <p className="text-sm font-semibold text-ink">{result?.model_version ?? "production-v1"}</p>
          </div>
        }
      >
        <div className="grid gap-6 xl:grid-cols-[0.92fr_1.08fr]">
          <form className="space-y-5" onSubmit={handleSubmit}>
            <div className="rounded-[28px] border border-dashed border-slate/25 bg-white/70 p-5">
              <label className="flex min-h-52 cursor-pointer flex-col items-center justify-center rounded-[24px] border border-slate/10 bg-gradient-to-br from-white to-mist px-6 py-10 text-center">
                {previewUrl ? (
                  <div className="relative h-48 w-full overflow-hidden rounded-[20px]">
                    <video className="h-full w-full object-cover" controls muted preload="metadata" src={previewUrl} />
                  </div>
                ) : (
                  <>
                    <p className="text-lg font-semibold text-ink">Drop an inspection video here</p>
                    <p className="mt-2 text-sm text-slate">or click to browse road surface footage</p>
                  </>
                )}
                <input
                  className="hidden"
                  name="file"
                  required
                  type="file"
                  accept="video/*"
                  onChange={(event) => {
                    const file = event.target.files?.[0];
                    setSelectedFileName(file?.name ?? "");
                    setPreviewUrl(file ? URL.createObjectURL(file) : null);
                    setResult(null);
                    setError(null);
                    setMessage(null);
                    setUploadProgress(0);
                  }}
                />
              </label>
              <div className="mt-4 flex items-center justify-between text-sm text-slate">
                <span>{selectedFileName || "No video selected yet"}</span>
                <span>MP4 / MOV / AVI</span>
              </div>
            </div>

            <div className="grid gap-4 rounded-[28px] bg-white/70 p-5 md:grid-cols-2">
              <div className="md:col-span-2">
                <label className="mb-2 block text-xs uppercase tracking-[0.2em] text-slate">Confidence Threshold</label>
                <input
                  className="h-2 w-full cursor-pointer appearance-none rounded-full bg-gradient-to-r from-moss via-amber to-ember"
                  max="1"
                  min="0.05"
                  step="0.05"
                  type="range"
                  value={confidenceThreshold}
                  onChange={(event) => setConfidenceThreshold(Number(event.target.value))}
                />
                <div className="mt-2 flex justify-between text-xs text-slate">
                  <span>0.05</span>
                  <span>{confidenceThreshold.toFixed(2)}</span>
                  <span>1.00</span>
                </div>
              </div>

              <div className="md:col-span-2">
                <label className="mb-2 block text-xs uppercase tracking-[0.2em] text-slate">Frame Skip</label>
                <input
                  className="h-2 w-full cursor-pointer appearance-none rounded-full bg-gradient-to-r from-ink/70 via-moss to-amber"
                  max="8"
                  min="1"
                  step="1"
                  type="range"
                  value={frameSkip}
                  onChange={(event) => setFrameSkip(Number(event.target.value))}
                />
                <div className="mt-2 flex justify-between text-xs text-slate">
                  <span>1</span>
                  <span>{frameSkip}</span>
                  <span>8</span>
                </div>
              </div>

              <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="latitude" placeholder="Latitude (optional)" />
              <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="longitude" placeholder="Longitude (optional)" />
              <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3 md:col-span-2" name="project_id" placeholder="Project ID (optional)" />
            </div>

            <button
              className="w-full rounded-2xl bg-gradient-to-r from-ink via-moss to-ember px-5 py-4 text-sm font-semibold text-paper transition hover:opacity-95 disabled:cursor-not-allowed disabled:opacity-60"
              disabled={loading}
              type="submit"
            >
              {loading ? "Analyzing road footage..." : "Run Video Detection"}
            </button>

            {(loading || uploadProgress > 0) ? (
              <div className="rounded-2xl border border-moss/20 bg-moss/10 px-4 py-4 text-sm text-ink">
                Upload and analysis progress: {uploadProgress}%.
              </div>
            ) : null}
            {error ? <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-4 text-sm text-rose-700">{error}</div> : null}
            {message ? <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-4 text-sm text-emerald-700">{message}</div> : null}
          </form>

          <div className="space-y-5">
            <div className="grid gap-5 md:grid-cols-2">
              <div className="mesh-card rounded-[28px] p-5 shadow-soft">
                <p className="text-xs uppercase tracking-[0.22em] text-slate">Selected Video</p>
                <div className="relative mt-4 h-52 overflow-hidden rounded-[22px] bg-white">
                  {previewUrl ? (
                    <video className="h-full w-full object-cover" controls muted preload="metadata" src={previewUrl} />
                  ) : (
                    <div className="flex h-full items-center justify-center text-sm text-slate">Preview will appear here after selection.</div>
                  )}
                </div>
              </div>
              <div className="mesh-card rounded-[28px] p-5 shadow-soft">
                <p className="text-xs uppercase tracking-[0.22em] text-slate">Annotated Output</p>
                <div className="relative mt-4 h-52 overflow-hidden rounded-[22px] bg-white">
                  {outputVideoUrl ? (
                    <video className="h-full w-full object-cover" controls preload="metadata" src={outputVideoUrl} />
                  ) : (
                    <div className="flex h-full items-center justify-center text-sm text-slate">Annotated video will appear after detection.</div>
                  )}
                </div>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <div className="rounded-[24px] bg-white/80 p-4 shadow-soft">
                <p className="text-xs uppercase tracking-[0.22em] text-slate">Total Potholes</p>
                <p className="mt-3 text-3xl font-semibold text-ink">{result?.total_unique_potholes ?? "—"}</p>
              </div>
              <div className="rounded-[24px] bg-white/80 p-4 shadow-soft">
                <p className="text-xs uppercase tracking-[0.22em] text-slate">Severity</p>
                <p className="mt-3 text-3xl font-semibold text-ink">{dominantSeverity(result?.severity_summary) ?? "—"}</p>
              </div>
              <div className="rounded-[24px] bg-white/80 p-4 shadow-soft">
                <p className="text-xs uppercase tracking-[0.22em] text-slate">Avg Confidence</p>
                <p className="mt-3 text-3xl font-semibold text-ink">
                  {result ? `${(result.average_confidence * 100).toFixed(1)}%` : "—"}
                </p>
              </div>
              <div className="rounded-[24px] bg-white/80 p-4 shadow-soft">
                <p className="text-xs uppercase tracking-[0.22em] text-slate">Repair Priority</p>
                <p className="mt-3 text-3xl font-semibold text-ink">
                  {result && bestRiskScore !== null ? repairPriority(dominantSeverity(result.severity_summary), bestRiskScore) : "—"}
                </p>
              </div>
            </div>

            <div className="glass-panel rounded-[28px] p-5 shadow-soft">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-xs uppercase tracking-[0.22em] text-slate">Detection Intelligence</p>
                  <h3 className="mt-2 text-xl font-semibold text-ink">Video Review Table</h3>
                </div>
                {result ? (
                  <div className="rounded-2xl bg-white/80 px-4 py-3 text-xs text-slate">
                    Processing time: <span className="font-semibold text-ink">{result.processing_time.toFixed(2)}s</span>
                  </div>
                ) : null}
              </div>

              {result ? (
                <div className="mt-5 space-y-4">
                  <div className="overflow-x-auto">
                    <table className="min-w-full border-separate border-spacing-y-3">
                      <thead>
                        <tr className="text-left text-xs uppercase tracking-[0.22em] text-slate">
                          <th className="px-3">Severity</th>
                          <th className="px-3">Count</th>
                          <th className="px-3">Risk Score</th>
                          <th className="px-3">Repair Priority</th>
                        </tr>
                      </thead>
                      <tbody>
                        {summaryRows.map((row) => {
                          const riskScore = computeRiskScore(row.severity, result.average_confidence);
                          return (
                            <tr key={row.severity} className="rounded-2xl bg-white/80 shadow-soft">
                              <td className="rounded-l-2xl px-3 py-4 text-sm font-medium text-ink">{row.severity}</td>
                              <td className="px-3 py-4 text-sm text-ink">{row.count}</td>
                              <td className="px-3 py-4 text-sm text-ink">{riskScore}/100</td>
                              <td className="rounded-r-2xl px-3 py-4 text-sm text-ink">{repairPriority(row.severity, riskScore)}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>

                  <div className="rounded-[24px] border border-dashed border-slate/20 bg-white/70 px-5 py-4 text-sm text-slate">
                    Frames processed: <span className="font-semibold text-ink">{result.frames_processed}</span>
                    {" · "}
                    Frames with detections: <span className="font-semibold text-ink">{result.frames_with_detections}</span>
                    {" · "}
                    Frame skip: <span className="font-semibold text-ink">{result.frame_skip}</span>
                  </div>

                  {keyFrames.length ? (
                    <div className="grid gap-4 sm:grid-cols-2">
                      {keyFrames.map((frame) => (
                        <div key={`${frame.frame_index}-${frame.url}`} className="overflow-hidden rounded-[24px] bg-white/80 shadow-soft">
                          <div className="relative h-40">
                            <Image alt={`High severity key frame ${frame.frame_index}`} className="object-cover" fill src={frame.url} unoptimized />
                          </div>
                          <div className="flex items-center justify-between px-4 py-3 text-sm">
                            <span className="font-semibold text-ink">Frame {frame.frame_index}</span>
                            <span className="text-slate">{frame.severity}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : null}
                </div>
              ) : (
                <div className="mt-5 rounded-[24px] border border-dashed border-slate/20 bg-white/70 px-5 py-10 text-center text-sm text-slate">
                  Run a detection to populate the video table with severity, confidence, risk score, and repair priority.
                </div>
              )}
            </div>
          </div>
        </div>
      </SectionCard>
    </div>
  );
}
