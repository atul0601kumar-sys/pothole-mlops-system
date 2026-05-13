"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { Role } from "@/lib/types";
import { useAuth } from "@/providers/auth-provider";

const navItems = [
  { href: "/dashboard", label: "Dashboard", roles: ["admin", "inspector", "viewer", "client"] },
  { href: "/upload-image", label: "Upload Image", roles: ["admin", "inspector", "client"] },
  { href: "/upload-video", label: "Upload Video", roles: ["admin", "inspector", "client"] },
  { href: "/live-detection", label: "Live Detection", roles: ["admin", "inspector"] },
  { href: "/detections", label: "Detections", roles: ["admin", "inspector", "viewer", "client"] },
  { href: "/map", label: "Map", roles: ["admin", "inspector", "viewer", "client"] },
  { href: "/reports", label: "Reports", roles: ["admin", "inspector", "viewer", "client"] },
  { href: "/projects", label: "Projects", roles: ["admin", "inspector", "viewer"] },
  { href: "/settings", label: "Settings", roles: ["admin", "inspector"] }
];

export function Sidebar() {
  const pathname = usePathname();
  const { user } = useAuth();
  const visibleItems = navItems.filter((item) => item.roles.includes((user?.role ?? "client") as Role));

  return (
    <aside className="glass-panel flex h-full flex-col rounded-[30px] px-5 py-6 shadow-panel">
      <div className="rounded-3xl bg-ink px-4 py-5 text-paper">
        <p className="text-xs uppercase tracking-[0.3em] text-paper/70">Pothole Ops</p>
        <h1 className="mt-3 text-2xl font-semibold">Field Intelligence Console</h1>
        <p className="mt-2 text-sm text-paper/70">Detection, repair workflow, and project visibility in one place.</p>
      </div>
      <nav className="mt-6 space-y-2">
        {visibleItems.map((item) => {
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center justify-between rounded-2xl px-4 py-3 text-sm font-medium transition ${
                active ? "bg-ink text-paper shadow-soft" : "text-ink hover:bg-white/70"
              }`}
            >
              <span>{item.label}</span>
              <span className={`h-2.5 w-2.5 rounded-full ${active ? "bg-amber" : "bg-slate/30"}`} />
            </Link>
          );
        })}
      </nav>
      <div className="mt-auto rounded-3xl bg-gradient-to-br from-amber/25 to-ember/20 p-4">
        <p className="text-xs uppercase tracking-[0.24em] text-slate">Flow</p>
        <p className="mt-2 text-sm text-ink">Detect, geo-tag, assign, repair, and audit without leaving the console.</p>
      </div>
    </aside>
  );
}
