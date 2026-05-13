"use client";

import { SectionCard } from "@/components/section-card";
import { getApiBaseUrl } from "@/lib/api";
import { useAuth } from "@/providers/auth-provider";

export default function SettingsPage() {
  const { user } = useAuth();
  return (
    <div className="grid gap-6 xl:grid-cols-2">
      <SectionCard title="Environment" eyebrow="Runtime">
        <dl className="space-y-4 text-sm text-ink">
          <div>
            <dt className="text-xs uppercase tracking-[0.22em] text-slate">API Base URL</dt>
            <dd className="mt-2 rounded-2xl bg-white/80 px-4 py-3">{getApiBaseUrl()}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase tracking-[0.22em] text-slate">Frontend Stack</dt>
            <dd className="mt-2 rounded-2xl bg-white/80 px-4 py-3">Next.js App Router + Tailwind CSS</dd>
          </div>
        </dl>
      </SectionCard>
      <SectionCard title="User Session" eyebrow="Access">
        <dl className="space-y-4 text-sm text-ink">
          <div>
            <dt className="text-xs uppercase tracking-[0.22em] text-slate">User</dt>
            <dd className="mt-2 rounded-2xl bg-white/80 px-4 py-3">{user?.full_name || user?.username}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase tracking-[0.22em] text-slate">Role</dt>
            <dd className="mt-2 rounded-2xl bg-white/80 px-4 py-3">{user?.role}</dd>
          </div>
        </dl>
      </SectionCard>
    </div>
  );
}
