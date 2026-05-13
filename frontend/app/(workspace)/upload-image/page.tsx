"use client";

import Image from "next/image";
import { useMemo, useState } from "react";

import { SectionCard } from "@/components/section-card";
import { getApiBaseUrl } from "@/lib/api";
import { useAuth } from "@/providers/auth-provider";

type DetectionRow = {
  class_id: number;
  class_name: string;
  confidence: number;
  bbox: number[];
  severity: string;
};

type ImagePredictionResult = {
  file_name: string;
  total_potholes: number;
  detections: DetectionRow[];
  average_confidence: number;
  max_severity: string;
  inference_time: number;
  annotated_image_path: string;
  model_version: string;
  location?: Record<string, unknown> | null;
  location_status?: string;
  location_source?: string;
  project_id?: number | null;
};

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

function formatLocalAsset(path?: string) {
  if (!path) return "";
  const normalized = path.replaceAll("\\", "/");
  if (normalized.startsWith("http://") || normalized.startsWith("https://")) return normalized;
  return `${getApiBaseUrl().replace(/\/+$/, "")}/${normalized.replace(/^\/+/, "")}`;
}

export default function UploadImagePage() {
  const { token } = useAuth();
  const [message, setMessage] = useState<string | null>(null);
  const [result, setResult] = useState<ImagePredictionResult | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [selectedFileName, setSelectedFileName] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    setMessage(null);
    const formData = new FormData(event.currentTarget);
    const file = formData.get("file");
    if (!(file instanceof File)) {
      setLoading(false);
      setError("Please choose an image before starting detection.");
      return;
    }
    const payload = new FormData();
    payload.append("file", file);
    ["latitude", "longitude", "road_name", "area_name", "city", "state", "pincode", "country", "project_id", "confidence_threshold"].forEach((key) => {
      const value = String(formData.get(key) || "").trim();
      if (value) payload.append(key, value);
    });
    try {
      const response = await fetch(`${getApiBaseUrl()}/api/predict/image`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: payload
      });
      if (!response.ok) {
        const bodyText = await response.text();
        throw new Error(bodyText || "Image detection failed.");
      }
      const body = (await response.json()) as ImagePredictionResult;
      setResult(body);
      setMessage("Image detection complete.");
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Image detection failed.");
    } finally {
      setLoading(false);
    }
  }

  const enrichedDetections = useMemo(() => {
    return (result?.detections ?? []).map((detection, index) => {
      const riskScore = computeRiskScore(detection.severity, detection.confidence);
      return {
        ...detection,
        id: `${detection.class_name}-${index}`,
        riskScore,
        repairPriority: repairPriority(detection.severity, riskScore)
      };
    });
  }, [result]);

  const annotatedImageUrl = useMemo(() => formatLocalAsset(result?.annotated_image_path), [result]);

  return (
    <div className="space-y-6">
      <SectionCard
        title="Image Upload Detection"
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
                    <Image alt="Selected preview" className="object-cover" fill src={previewUrl} unoptimized />
                  </div>
                ) : (
                  <>
                    <p className="text-lg font-semibold text-ink">Drop an inspection image here</p>
                    <p className="mt-2 text-sm text-slate">or click to browse road surface snapshots</p>
                  </>
                )}
                <input
                  className="hidden"
                  name="file"
                  required
                  type="file"
                  accept="image/*"
                  onChange={(event) => {
                    const file = event.target.files?.[0];
                    setSelectedFileName(file?.name ?? "");
                    setPreviewUrl(file ? URL.createObjectURL(file) : null);
                    setResult(null);
                    setError(null);
                    setMessage(null);
                  }}
                />
              </label>
              <div className="mt-4 flex items-center justify-between text-sm text-slate">
                <span>{selectedFileName || "No image selected yet"}</span>
                <span>JPEG / PNG</span>
              </div>
            </div>

            <div className="grid gap-4 rounded-[28px] bg-white/70 p-5 md:grid-cols-2">
              <div className="md:col-span-2">
                <label className="mb-2 block text-xs uppercase tracking-[0.2em] text-slate">Confidence Threshold</label>
                <input
                  className="h-2 w-full cursor-pointer appearance-none rounded-full bg-gradient-to-r from-moss via-amber to-ember"
                  defaultValue="0.25"
                  max="1"
                  min="0.05"
                  name="confidence_threshold"
                  step="0.05"
                  type="range"
                />
                <div className="mt-2 flex justify-between text-xs text-slate">
                  <span>0.05</span>
                  <span>1.00</span>
                </div>
              </div>
              <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="latitude" placeholder="Latitude (optional)" />
              <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="longitude" placeholder="Longitude (optional)" />
              <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="project_id" placeholder="Project ID (optional)" />
              <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="road_name" placeholder="Road name" />
              <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="area_name" placeholder="Area / sector" />
              <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="city" placeholder="City" />
            </div>

            <button
              className="w-full rounded-2xl bg-gradient-to-r from-ink via-moss to-ember px-5 py-4 text-sm font-semibold text-paper transition hover:opacity-95 disabled:cursor-not-allowed disabled:opacity-60"
              disabled={loading}
              type="submit"
            >
              {loading ? "Analyzing surface..." : "Run Image Detection"}
            </button>

            {loading ? (
              <div className="rounded-2xl border border-moss/20 bg-moss/10 px-4 py-4 text-sm text-ink">
                Model is processing your image, extracting pothole regions, and preparing the annotated output.
              </div>
            ) : null}
            {error ? <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-4 text-sm text-rose-700">{error}</div> : null}
            {message ? <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-4 text-sm text-emerald-700">{message}</div> : null}
          </form>

          <div className="space-y-5">
            <div className="grid gap-5 md:grid-cols-2">
              <div className="mesh-card rounded-[28px] p-5 shadow-soft">
                <p className="text-xs uppercase tracking-[0.22em] text-slate">Selected Image</p>
                <div className="relative mt-4 h-52 overflow-hidden rounded-[22px] bg-white">
                  {previewUrl ? (
                    <Image alt="Selected image preview" className="object-cover" fill src={previewUrl} unoptimized />
                  ) : (
                    <div className="flex h-full items-center justify-center text-sm text-slate">Preview will appear here after selection.</div>
                  )}
                </div>
              </div>
              <div className="mesh-card rounded-[28px] p-5 shadow-soft">
                <p className="text-xs uppercase tracking-[0.22em] text-slate">Annotated Output</p>
                <div className="relative mt-4 h-52 overflow-hidden rounded-[22px] bg-white">
                  {annotatedImageUrl ? (
                    <Image alt="Annotated pothole output" className="object-cover" fill src={annotatedImageUrl} unoptimized />
                  ) : (
                    <div className="flex h-full items-center justify-center text-sm text-slate">Annotated image will appear after detection.</div>
                  )}
                </div>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <div className="rounded-[24px] bg-white/80 p-4 shadow-soft">
                <p className="text-xs uppercase tracking-[0.22em] text-slate">Total Potholes</p>
                <p className="mt-3 text-3xl font-semibold text-ink">{result?.total_potholes ?? "—"}</p>
              </div>
              <div className="rounded-[24px] bg-white/80 p-4 shadow-soft">
                <p className="text-xs uppercase tracking-[0.22em] text-slate">Severity</p>
                <p className="mt-3 text-3xl font-semibold text-ink">{result?.max_severity ?? "—"}</p>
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
                  {enrichedDetections[0] ? repairPriority(result?.max_severity ?? "Low", Math.max(...enrichedDetections.map((item) => item.riskScore))) : "—"}
                </p>
              </div>
            </div>

            <div className="glass-panel rounded-[28px] p-5 shadow-soft">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-xs uppercase tracking-[0.22em] text-slate">Detection Intelligence</p>
                  <h3 className="mt-2 text-xl font-semibold text-ink">Pothole Review Table</h3>
                </div>
                {result?.location ? (
                  <div className="rounded-2xl bg-white/80 px-4 py-3 text-xs text-slate">
                    Location source: <span className="font-semibold text-ink">{result.location_source}</span>
                  </div>
                ) : null}
              </div>

              {enrichedDetections.length ? (
                <div className="mt-5 overflow-x-auto">
                  <table className="min-w-full border-separate border-spacing-y-3">
                    <thead>
                      <tr className="text-left text-xs uppercase tracking-[0.22em] text-slate">
                        <th className="px-3">Class</th>
                        <th className="px-3">Confidence</th>
                        <th className="px-3">Severity</th>
                        <th className="px-3">Risk Score</th>
                        <th className="px-3">Repair Priority</th>
                        <th className="px-3">Bounding Box</th>
                      </tr>
                    </thead>
                    <tbody>
                      {enrichedDetections.map((detection) => (
                        <tr key={detection.id} className="rounded-2xl bg-white/80 shadow-soft">
                          <td className="rounded-l-2xl px-3 py-4 text-sm font-medium text-ink">{detection.class_name}</td>
                          <td className="px-3 py-4 text-sm text-ink">{(detection.confidence * 100).toFixed(1)}%</td>
                          <td className="px-3 py-4 text-sm text-ink">{detection.severity}</td>
                          <td className="px-3 py-4 text-sm text-ink">{detection.riskScore}/100</td>
                          <td className="px-3 py-4 text-sm text-ink">{detection.repairPriority}</td>
                          <td className="rounded-r-2xl px-3 py-4 text-xs text-slate">{detection.bbox.join(", ")}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="mt-5 rounded-[24px] border border-dashed border-slate/20 bg-white/70 px-5 py-10 text-center text-sm text-slate">
                  Run a detection to populate the pothole table with severity, confidence, risk score, and repair priority.
                </div>
              )}
            </div>
          </div>
        </div>
      </SectionCard>
    </div>
  );
}
