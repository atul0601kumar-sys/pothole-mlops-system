"use client";

import Image from "next/image";
import { useEffect, useMemo, useState } from "react";

import { SectionCard } from "@/components/section-card";
import { StatusPill } from "@/components/status-pill";
import { apiFetch, getApiBaseUrl } from "@/lib/api";
import { DetectionHistoryItem, Project, Role } from "@/lib/types";
import { useAuth } from "@/providers/auth-provider";

const PAGE_SIZE = 10;
const STATUS_OPTIONS = ["detected", "verified", "assigned", "in_progress", "repaired", "rejected"];

function formatMediaUrl(path?: string | null) {
  if (!path) return "";
  const normalized = path.replaceAll("\\", "/");
  if (normalized.startsWith("http://") || normalized.startsWith("https://")) return normalized;
  return `${getApiBaseUrl().replace(/\/+$/, "")}/${normalized.replace(/^\/+/, "")}`;
}

function canUpdateStatus(role?: Role | null) {
  return role === "admin" || role === "inspector";
}

function canDelete(role?: Role | null) {
  return role === "admin";
}

function isImagePath(path?: string | null) {
  return Boolean(path && /\.(png|jpe?g|webp)$/i.test(path));
}

function formatDateTime(value?: string | null) {
  if (!value) return "—";
  return new Date(value).toLocaleString();
}

export default function DetectionsPage() {
  const { token, user, loading: authLoading } = useAuth();
  const [detections, setDetections] = useState<DetectionHistoryItem[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedDetection, setSelectedDetection] = useState<DetectionHistoryItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [statusBusy, setStatusBusy] = useState(false);
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [filters, setFilters] = useState({
    severity: "",
    dateFrom: "",
    dateTo: "",
    confidenceMin: "",
    projectId: "",
    repairStatus: "",
    search: "",
  });
  const defaultFilters = {
    severity: "",
    dateFrom: "",
    dateTo: "",
    confidenceMin: "",
    projectId: "",
    repairStatus: "",
    search: "",
  };

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  const projectLookup = useMemo(() => {
    return new Map(projects.map((project) => [project.id, project.name]));
  }, [projects]);

  async function loadProjects() {
    if (!token) return;
    try {
      const payload = await apiFetch<Project[]>("/api/projects", {}, token);
      setProjects(payload);
    } catch {
      setProjects([]);
    }
  }

  async function loadDetections(nextPage = page, activeFilters = filters) {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (activeFilters.severity) params.set("severity", activeFilters.severity);
      if (activeFilters.dateFrom) params.set("date_from", activeFilters.dateFrom);
      if (activeFilters.dateTo) params.set("date_to", activeFilters.dateTo);
      if (activeFilters.confidenceMin) params.set("confidence_min", activeFilters.confidenceMin);
      if (activeFilters.projectId) params.set("project_id", activeFilters.projectId);
      if (activeFilters.repairStatus) params.set("repair_status", activeFilters.repairStatus);
      if (activeFilters.search) params.set("search", activeFilters.search);
      params.set("offset", String((nextPage - 1) * PAGE_SIZE));
      params.set("limit", String(PAGE_SIZE));

      const payload = await apiFetch<{ items: DetectionHistoryItem[]; total: number }>(`/history?${params.toString()}`, {}, token);
      setDetections(payload.items);
      setTotal(payload.total);
      setPage(nextPage);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Unable to load detection history.");
    } finally {
      setLoading(false);
    }
  }

  async function openDetail(id: number) {
    if (!token) return;
    setDetailLoading(true);
    setDetailError(null);
    try {
      const payload = await apiFetch<DetectionHistoryItem>(`/api/detections/${id}`, {}, token);
      setSelectedDetection(payload);
    } catch (requestError) {
      setDetailError(requestError instanceof Error ? requestError.message : "Unable to load detection details.");
      setSelectedDetection(null);
    } finally {
      setDetailLoading(false);
    }
  }

  async function handleStatusUpdate(formData: FormData) {
    if (!token || !selectedDetection) return;
    setStatusBusy(true);
    setDetailError(null);
    try {
      const payload = {
        workflow_status: String(formData.get("workflow_status") || selectedDetection.workflow_status || "detected"),
        assigned_contractor: String(formData.get("assigned_contractor") || "").trim() || null,
        repair_deadline: String(formData.get("repair_deadline") || "").trim() || null,
      };
      const updated = await apiFetch<DetectionHistoryItem>(`/api/detections/${selectedDetection.id}/status`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }, token);
      setSelectedDetection(updated);
      await loadDetections(page);
    } catch (requestError) {
      setDetailError(requestError instanceof Error ? requestError.message : "Unable to update detection status.");
    } finally {
      setStatusBusy(false);
    }
  }

  async function handleDelete() {
    if (!token || !selectedDetection || !canDelete(user?.role)) return;
    setDeleteBusy(true);
    setDetailError(null);
    try {
      await apiFetch<{ detail: string }>(`/api/detections/${selectedDetection.id}`, { method: "DELETE" }, token);
      setSelectedDetection(null);
      await loadDetections(page);
    } catch (requestError) {
      setDetailError(requestError instanceof Error ? requestError.message : "Unable to delete detection.");
    } finally {
      setDeleteBusy(false);
    }
  }

  useEffect(() => {
    if (!token) return;
    loadProjects();
  }, [token]);

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }
    loadDetections(1);
  }, [token]);

  const detailAnnotatedUrl = formatMediaUrl(selectedDetection?.output_file_path);

  if (authLoading) {
    return (
      <SectionCard title="Detection History" eyebrow="Operations Archive">
        <div className="rounded-[24px] bg-white/70 px-5 py-16 text-center text-sm text-slate">Loading your workspace…</div>
      </SectionCard>
    );
  }

  if (!token) {
    return (
      <SectionCard title="Detection History" eyebrow="Operations Archive">
        <div className="rounded-[24px] border border-dashed border-slate/20 bg-white/70 px-5 py-16 text-center text-sm text-slate">
          Sign in to review detections, repair workflow, and annotated outputs.
        </div>
      </SectionCard>
    );
  }

  return (
    <div className="space-y-6">
      <SectionCard
        title="Detection History"
        eyebrow="Operations Archive"
        action={
          <div className="rounded-2xl bg-gradient-to-r from-moss/15 to-amber/15 px-4 py-2 text-right">
            <p className="text-xs uppercase tracking-[0.22em] text-slate">Records</p>
            <p className="text-sm font-semibold text-ink">{total}</p>
          </div>
        }
      >
        <div className="space-y-6">
          <div className="grid gap-4 rounded-[28px] bg-white/75 p-5 md:grid-cols-2 xl:grid-cols-4">
            <select
              className="rounded-2xl border border-slate/20 bg-white px-4 py-3 text-sm text-ink"
              value={filters.severity}
              onChange={(event) => setFilters((current) => ({ ...current, severity: event.target.value }))}
            >
              <option value="">All Severity</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
              <option value="N/A">N/A</option>
            </select>

            <select
              className="rounded-2xl border border-slate/20 bg-white px-4 py-3 text-sm text-ink"
              value={filters.repairStatus}
              onChange={(event) => setFilters((current) => ({ ...current, repairStatus: event.target.value }))}
            >
              <option value="">All Repair Status</option>
              {STATUS_OPTIONS.map((status) => (
                <option key={status} value={status}>
                  {status.replaceAll("_", " ")}
                </option>
              ))}
            </select>

            <select
              className="rounded-2xl border border-slate/20 bg-white px-4 py-3 text-sm text-ink"
              value={filters.projectId}
              onChange={(event) => setFilters((current) => ({ ...current, projectId: event.target.value }))}
            >
              <option value="">All Projects</option>
              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name}
                </option>
              ))}
            </select>

            <input
              className="rounded-2xl border border-slate/20 bg-white px-4 py-3 text-sm text-ink"
              placeholder="Min confidence (0 to 1)"
              value={filters.confidenceMin}
              onChange={(event) => setFilters((current) => ({ ...current, confidenceMin: event.target.value }))}
            />

            <input
              className="rounded-2xl border border-slate/20 bg-white px-4 py-3 text-sm text-ink"
              type="date"
              value={filters.dateFrom}
              onChange={(event) => setFilters((current) => ({ ...current, dateFrom: event.target.value }))}
            />

            <input
              className="rounded-2xl border border-slate/20 bg-white px-4 py-3 text-sm text-ink"
              type="date"
              value={filters.dateTo}
              onChange={(event) => setFilters((current) => ({ ...current, dateTo: event.target.value }))}
            />

            <input
              className="rounded-2xl border border-slate/20 bg-white px-4 py-3 text-sm text-ink xl:col-span-2"
              placeholder="Search filename, road, or area"
              value={filters.search}
              onChange={(event) => setFilters((current) => ({ ...current, search: event.target.value }))}
            />

            <div className="flex gap-3 xl:col-span-4">
              <button
                className="rounded-2xl bg-gradient-to-r from-ink via-moss to-ember px-5 py-3 text-sm font-semibold text-paper"
                type="button"
                onClick={() => loadDetections(1)}
              >
                Apply Filters
              </button>
              <button
                className="rounded-2xl border border-slate/20 bg-white px-5 py-3 text-sm font-semibold text-ink"
                type="button"
                onClick={() => {
                  setFilters({
                    ...defaultFilters,
                  });
                  void loadDetections(1, defaultFilters);
                }}
              >
                Reset
              </button>
            </div>
          </div>

          {error ? <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-4 text-sm text-rose-700">{error}</div> : null}

          {loading ? (
            <div className="rounded-[24px] bg-white/70 px-5 py-16 text-center text-sm text-slate">Loading detections and annotated outputs…</div>
          ) : detections.length === 0 ? (
            <div className="rounded-[24px] border border-dashed border-slate/20 bg-white/70 px-5 py-16 text-center text-sm text-slate">
              No detections match the current filters yet.
            </div>
          ) : (
            <div className="overflow-x-auto rounded-[28px] bg-white/75 p-3 shadow-soft">
              <table className="min-w-full border-separate border-spacing-y-3">
                <thead>
                  <tr className="text-left text-xs uppercase tracking-[0.22em] text-slate">
                    <th className="px-3 pb-2">File</th>
                    <th className="px-3 pb-2">Road / Area</th>
                    <th className="px-3 pb-2">Severity</th>
                    <th className="px-3 pb-2">Confidence</th>
                    <th className="px-3 pb-2">Project</th>
                    <th className="px-3 pb-2">Repair Status</th>
                    <th className="px-3 pb-2">Detected</th>
                    <th className="px-3 pb-2 text-right">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {detections.map((item) => (
                    <tr key={item.id} className="rounded-2xl bg-white shadow-soft">
                      <td className="rounded-l-2xl px-3 py-4 text-sm text-ink">
                        <div className="font-semibold">{item.file_name}</div>
                        <div className="mt-1 text-xs uppercase tracking-[0.18em] text-slate">{item.input_type}</div>
                      </td>
                      <td className="px-3 py-4 text-sm text-ink">
                        <div>{item.road_name || "Unknown road"}</div>
                        <div className="mt-1 text-xs text-slate">{item.area_name || item.city || "Area not set"}</div>
                      </td>
                      <td className="px-3 py-4"><StatusPill value={item.severity_summary} /></td>
                      <td className="px-3 py-4 text-sm text-ink">{(item.average_confidence * 100).toFixed(1)}%</td>
                      <td className="px-3 py-4 text-sm text-ink">{item.project_id ? projectLookup.get(item.project_id) || `Project ${item.project_id}` : "—"}</td>
                      <td className="px-3 py-4"><StatusPill value={item.workflow_status || "detected"} /></td>
                      <td className="px-3 py-4 text-sm text-ink">{formatDateTime(item.created_at)}</td>
                      <td className="rounded-r-2xl px-3 py-4 text-right">
                        <button
                          className="rounded-2xl border border-slate/20 bg-white px-4 py-2 text-sm font-semibold text-ink"
                          type="button"
                          onClick={() => openDetail(item.id)}
                        >
                          View
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="flex items-center justify-between rounded-[24px] bg-white/75 px-5 py-4">
            <p className="text-sm text-slate">
              Page {page} of {totalPages}
            </p>
            <div className="flex gap-3">
              <button
                className="rounded-2xl border border-slate/20 bg-white px-4 py-2 text-sm font-semibold text-ink disabled:opacity-50"
                disabled={page <= 1 || loading}
                type="button"
                onClick={() => loadDetections(page - 1)}
              >
                Previous
              </button>
              <button
                className="rounded-2xl border border-slate/20 bg-white px-4 py-2 text-sm font-semibold text-ink disabled:opacity-50"
                disabled={page >= totalPages || loading}
                type="button"
                onClick={() => loadDetections(page + 1)}
              >
                Next
              </button>
            </div>
          </div>
        </div>
      </SectionCard>

      {(selectedDetection || detailLoading || detailError) ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/45 p-4">
          <div className="max-h-[92vh] w-full max-w-5xl overflow-y-auto rounded-[32px] bg-paper p-6 shadow-panel">
            <div className="mb-5 flex items-start justify-between gap-4">
              <div>
                <p className="text-xs uppercase tracking-[0.22em] text-slate">Detection Detail</p>
                <h2 className="mt-2 text-2xl font-semibold text-ink">{selectedDetection?.file_name || "Loading…"}</h2>
              </div>
              <button
                className="rounded-2xl border border-slate/20 bg-white px-4 py-2 text-sm font-semibold text-ink"
                type="button"
                onClick={() => {
                  setSelectedDetection(null);
                  setDetailError(null);
                }}
              >
                Close
              </button>
            </div>

            {detailLoading ? (
              <div className="rounded-[24px] bg-white/70 px-5 py-16 text-center text-sm text-slate">Loading detection detail…</div>
            ) : detailError ? (
              <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-4 text-sm text-rose-700">{detailError}</div>
            ) : selectedDetection ? (
              <div className="grid gap-6 xl:grid-cols-[1.02fr_0.98fr]">
                <div className="space-y-5">
                  <div className="grid gap-4 sm:grid-cols-2">
                    <div className="rounded-[24px] bg-white/80 p-4 shadow-soft">
                      <p className="text-xs uppercase tracking-[0.22em] text-slate">Severity</p>
                      <div className="mt-3"><StatusPill value={selectedDetection.severity_summary} /></div>
                    </div>
                    <div className="rounded-[24px] bg-white/80 p-4 shadow-soft">
                      <p className="text-xs uppercase tracking-[0.22em] text-slate">Repair Status</p>
                      <div className="mt-3"><StatusPill value={selectedDetection.workflow_status || "detected"} /></div>
                    </div>
                    <div className="rounded-[24px] bg-white/80 p-4 shadow-soft">
                      <p className="text-xs uppercase tracking-[0.22em] text-slate">Confidence</p>
                      <p className="mt-3 text-2xl font-semibold text-ink">{(selectedDetection.average_confidence * 100).toFixed(1)}%</p>
                    </div>
                    <div className="rounded-[24px] bg-white/80 p-4 shadow-soft">
                      <p className="text-xs uppercase tracking-[0.22em] text-slate">Total Detections</p>
                      <p className="mt-3 text-2xl font-semibold text-ink">{selectedDetection.total_detections}</p>
                    </div>
                  </div>

                  <div className="rounded-[28px] bg-white/80 p-5 shadow-soft">
                    <p className="text-xs uppercase tracking-[0.22em] text-slate">Context</p>
                    <div className="mt-4 grid gap-3 sm:grid-cols-2">
                      <div><span className="text-xs uppercase tracking-[0.18em] text-slate">Road</span><p className="mt-1 text-sm text-ink">{selectedDetection.road_name || "—"}</p></div>
                      <div><span className="text-xs uppercase tracking-[0.18em] text-slate">Area</span><p className="mt-1 text-sm text-ink">{selectedDetection.area_name || "—"}</p></div>
                      <div><span className="text-xs uppercase tracking-[0.18em] text-slate">Project</span><p className="mt-1 text-sm text-ink">{selectedDetection.project_id ? projectLookup.get(selectedDetection.project_id) || `Project ${selectedDetection.project_id}` : "—"}</p></div>
                      <div><span className="text-xs uppercase tracking-[0.18em] text-slate">Detected At</span><p className="mt-1 text-sm text-ink">{formatDateTime(selectedDetection.created_at)}</p></div>
                      <div><span className="text-xs uppercase tracking-[0.18em] text-slate">Contractor</span><p className="mt-1 text-sm text-ink">{selectedDetection.assigned_contractor || "—"}</p></div>
                      <div><span className="text-xs uppercase tracking-[0.18em] text-slate">Repair Deadline</span><p className="mt-1 text-sm text-ink">{selectedDetection.repair_deadline || "—"}</p></div>
                    </div>
                  </div>

                  {canUpdateStatus(user?.role) ? (
                    <form
                      className="rounded-[28px] bg-white/80 p-5 shadow-soft"
                      onSubmit={(event) => {
                        event.preventDefault();
                        void handleStatusUpdate(new FormData(event.currentTarget));
                      }}
                    >
                      <div className="flex items-center justify-between gap-3">
                        <div>
                          <p className="text-xs uppercase tracking-[0.22em] text-slate">Workflow Control</p>
                          <h3 className="mt-2 text-xl font-semibold text-ink">Update Repair Status</h3>
                        </div>
                        {canDelete(user?.role) ? (
                          <button
                            className="rounded-2xl bg-rose-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
                            disabled={deleteBusy}
                            type="button"
                            onClick={() => void handleDelete()}
                          >
                            {deleteBusy ? "Deleting..." : "Delete"}
                          </button>
                        ) : null}
                      </div>

                      <div className="mt-5 grid gap-4 md:grid-cols-3">
                        <select className="rounded-2xl border border-slate/20 bg-white px-4 py-3 text-sm text-ink" defaultValue={selectedDetection.workflow_status || "detected"} name="workflow_status">
                          {STATUS_OPTIONS.map((status) => (
                            <option key={status} value={status}>
                              {status.replaceAll("_", " ")}
                            </option>
                          ))}
                        </select>
                        <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3 text-sm text-ink" defaultValue={selectedDetection.assigned_contractor || ""} name="assigned_contractor" placeholder="Assigned contractor" />
                        <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3 text-sm text-ink" defaultValue={selectedDetection.repair_deadline || ""} name="repair_deadline" placeholder="Repair deadline" />
                      </div>

                      <button
                        className="mt-4 rounded-2xl bg-gradient-to-r from-ink via-moss to-ember px-5 py-3 text-sm font-semibold text-paper disabled:opacity-60"
                        disabled={statusBusy}
                        type="submit"
                      >
                        {statusBusy ? "Saving..." : "Save Status Update"}
                      </button>
                    </form>
                  ) : null}
                </div>

                <div className="space-y-5">
                  <div className="rounded-[28px] bg-white/80 p-5 shadow-soft">
                    <p className="text-xs uppercase tracking-[0.22em] text-slate">Annotated Output</p>
                    <div className="mt-4 overflow-hidden rounded-[24px] bg-mist">
                      {detailAnnotatedUrl && isImagePath(selectedDetection.output_file_path) ? (
                        <div className="relative h-[360px]">
                          <Image alt="Annotated detection" className="object-cover" fill src={detailAnnotatedUrl} unoptimized />
                        </div>
                      ) : detailAnnotatedUrl ? (
                        <video className="h-[360px] w-full object-cover" controls preload="metadata" src={detailAnnotatedUrl} />
                      ) : (
                        <div className="flex h-[360px] items-center justify-center text-sm text-slate">Annotated preview not available.</div>
                      )}
                    </div>
                  </div>

                  <div className="rounded-[28px] bg-white/80 p-5 shadow-soft">
                    <p className="text-xs uppercase tracking-[0.22em] text-slate">Model Record</p>
                    <pre className="mt-4 overflow-x-auto rounded-[24px] bg-ink p-4 text-xs text-paper">
{JSON.stringify(selectedDetection.metadata_json || {}, null, 2)}
                    </pre>
                  </div>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      ) : null}
    </div>
  );
}
