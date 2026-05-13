"use client";

import { useMemo } from "react";
import { useRouter } from "next/navigation";

import { useAuth } from "@/providers/auth-provider";
import { useTheme } from "@/providers/theme-provider";

export function Topbar() {
  const { logout, user } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const router = useRouter();
  const initials = useMemo(() => {
    const source = user?.full_name || user?.username || "OP";
    return source
      .split(" ")
      .map((chunk) => chunk[0])
      .join("")
      .slice(0, 2)
      .toUpperCase();
  }, [user]);

  return (
    <header className="glass-panel flex items-center justify-between rounded-[28px] px-6 py-4 shadow-soft">
      <div>
        <p className="text-xs uppercase tracking-[0.28em] text-slate">Operations Layer</p>
        <h2 className="mt-1 text-2xl font-semibold text-ink">City Road Health Monitor</h2>
      </div>
      <div className="flex items-center gap-4">
        <div className="hidden rounded-2xl bg-white/70 px-4 py-2 text-right md:block">
          <p className="text-sm font-semibold text-ink">{user?.full_name || user?.username}</p>
          <p className="text-xs text-slate">{user?.email}</p>
          <p className="mt-1 text-xs uppercase tracking-[0.2em] text-slate">{user?.role}</p>
        </div>
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-ink text-sm font-semibold text-paper">
          {initials}
        </div>
        <button
          onClick={toggleTheme}
          className="rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm font-semibold text-ink transition hover:border-ink/20 hover:bg-ink hover:text-paper"
          type="button"
        >
          {theme === "dark" ? "Light" : "Dark"}
        </button>
        <button
          onClick={() => {
            logout();
            router.push("/login");
          }}
          className="rounded-2xl border border-ink/10 bg-white px-4 py-3 text-sm font-semibold text-ink transition hover:border-ink/20 hover:bg-ink hover:text-paper"
        >
          Logout
        </button>
      </div>
    </header>
  );
}
