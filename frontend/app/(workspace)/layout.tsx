"use client";

import { useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";

import { Sidebar } from "@/components/sidebar";
import { Topbar } from "@/components/topbar";
import { useAuth } from "@/providers/auth-provider";

export default function WorkspaceLayout({ children }: { children: React.ReactNode }) {
  const { loading, isAuthenticated } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (!loading && !isAuthenticated && pathname !== "/login") {
      router.replace("/login");
    }
  }, [isAuthenticated, loading, pathname, router]);

  if (loading || !isAuthenticated) {
    return <main className="flex min-h-screen items-center justify-center text-slate">Loading workspace...</main>;
  }

  return (
    <main className="min-h-screen p-4 md:p-6">
      <div className="grid min-h-[calc(100vh-2rem)] gap-6 lg:grid-cols-[300px_1fr]">
        <Sidebar />
        <div className="space-y-6">
          <Topbar />
          <div className="space-y-6">{children}</div>
        </div>
      </div>
    </main>
  );
}
