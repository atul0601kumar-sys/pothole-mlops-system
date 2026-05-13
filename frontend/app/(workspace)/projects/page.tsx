"use client";

import { useEffect, useState } from "react";

import { DataTable } from "@/components/data-table";
import { SectionCard } from "@/components/section-card";
import { StatusPill } from "@/components/status-pill";
import { apiFetch } from "@/lib/api";
import { Project } from "@/lib/types";
import { useAuth } from "@/providers/auth-provider";

export default function ProjectsPage() {
  const { token } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [message, setMessage] = useState<string | null>(null);

  async function loadProjects() {
    if (!token) return;
    apiFetch<Project[]>("/api/projects", {}, token).then(setProjects).catch(console.error);
  }

  useEffect(() => {
    loadProjects();
  }, [token]);

  async function handleCreate(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    const formData = new FormData(event.currentTarget);
    const payload = {
      name: String(formData.get("name") || ""),
      client_name: String(formData.get("client_name") || ""),
      road_name: String(formData.get("road_name") || ""),
      area: String(formData.get("area") || ""),
      city: String(formData.get("city") || ""),
      state: String(formData.get("state") || ""),
      start_date: String(formData.get("start_date") || ""),
      status: String(formData.get("status") || "active")
    };
    const response = await fetch(`${process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000"}/api/projects`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });
    if (!response.ok) {
      setMessage("Unable to create project. This action requires inspector or admin access.");
      return;
    }
    setMessage("Project created.");
    await loadProjects();
    (event.currentTarget as HTMLFormElement).reset();
  }

  return (
    <div className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">
      <SectionCard title="Create Project" eyebrow="Inspection Intake">
        <form className="grid gap-4" onSubmit={handleCreate}>
          <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="name" placeholder="Project name" required />
          <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="client_name" placeholder="Client name" required />
          <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="road_name" placeholder="Road name" />
          <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="area" placeholder="Area" />
          <div className="grid gap-4 md:grid-cols-2">
            <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="city" placeholder="City" />
            <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="state" placeholder="State" />
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            <input className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="start_date" placeholder="YYYY-MM-DD" />
            <select className="rounded-2xl border border-slate/20 bg-white px-4 py-3" name="status" defaultValue="active">
              <option value="active">Active</option>
              <option value="planned">Planned</option>
              <option value="completed">Completed</option>
              <option value="on_hold">On Hold</option>
            </select>
          </div>
          <button className="rounded-2xl bg-ink px-5 py-3 text-sm font-semibold text-paper" type="submit">
            Create Project
          </button>
          {message ? <p className="text-sm text-slate">{message}</p> : null}
        </form>
      </SectionCard>
      <SectionCard title="Projects" eyebrow="Inspection Programs">
        <DataTable
          columns={[
            { key: "name", label: "Project" },
            { key: "client_name", label: "Client" },
            { key: "city", label: "City" },
            { key: "state", label: "State" },
            { key: "status", label: "Status", render: (item) => <StatusPill value={String(item.status)} /> },
            { key: "detections_count", label: "Detections" }
          ]}
          rows={projects}
        />
      </SectionCard>
    </div>
  );
}
