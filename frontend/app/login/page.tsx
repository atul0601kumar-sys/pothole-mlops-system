"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";

import { authLogin, authRegister, getApiBaseUrl } from "@/lib/api";
import { useAuth } from "@/providers/auth-provider";

export default function LoginPage() {
  const router = useRouter();
  const { isAuthenticated, loading: authLoading, login } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!authLoading && isAuthenticated) {
      router.replace("/dashboard");
    }
  }, [authLoading, isAuthenticated, router]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    const formData = new FormData(event.currentTarget);
    try {
      const response =
        mode === "login"
          ? await authLogin(String(formData.get("username")), String(formData.get("password")))
          : await authRegister({
              username: String(formData.get("username")),
              email: String(formData.get("email")),
              password: String(formData.get("password")),
              full_name: String(formData.get("full_name") || ""),
              role: "client"
            });
      login(response.access_token, response.user);
      router.push("/dashboard");
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  }

  if (authLoading) {
    return <main className="flex min-h-screen items-center justify-center text-slate">Preparing secure login...</main>;
  }

  return (
    <main className="flex min-h-screen items-center justify-center px-6 py-12">
      <div className="grid w-full max-w-6xl gap-8 lg:grid-cols-[1.1fr_0.9fr]">
        <section className="rounded-[34px] bg-ink p-10 text-paper shadow-panel">
          <p className="text-xs uppercase tracking-[0.34em] text-paper/60">Next.js + Tailwind Frontend</p>
          <h1 className="mt-6 max-w-xl text-5xl font-semibold leading-tight">
            Dynamic, field-ready pothole command center for operations teams.
          </h1>
          <p className="mt-6 max-w-xl text-base leading-7 text-paper/70">
            Manage detections, verify location intelligence, assign repairs, and monitor contractor execution from one
            polished control surface.
          </p>
          <div className="mt-10 grid gap-4 sm:grid-cols-3">
            <div className="rounded-3xl bg-white/10 p-5">
              <p className="text-sm text-paper/70">Vision</p>
              <p className="mt-3 text-2xl font-semibold">YOLO + FastAPI</p>
            </div>
            <div className="rounded-3xl bg-white/10 p-5">
              <p className="text-sm text-paper/70">Ops</p>
              <p className="mt-3 text-2xl font-semibold">Projects + Repairs</p>
            </div>
            <div className="rounded-3xl bg-white/10 p-5">
              <p className="text-sm text-paper/70">API</p>
              <p className="mt-3 text-2xl font-semibold">{getApiBaseUrl()}</p>
            </div>
          </div>
        </section>

        <section className="glass-panel rounded-[34px] p-8 shadow-panel">
          <div className="flex gap-3 rounded-2xl bg-white/75 p-2">
            <button
              className={`flex-1 rounded-2xl px-4 py-3 text-sm font-semibold ${mode === "login" ? "bg-ink text-paper" : "text-ink"}`}
              onClick={() => setMode("login")}
              type="button"
            >
              Login
            </button>
            <button
              className={`flex-1 rounded-2xl px-4 py-3 text-sm font-semibold ${
                mode === "register" ? "bg-ink text-paper" : "text-ink"
              }`}
              onClick={() => setMode("register")}
              type="button"
            >
              Register
            </button>
          </div>

          <form className="mt-8 space-y-4" onSubmit={handleSubmit}>
            <input
              className="w-full rounded-2xl border border-slate/20 bg-white px-4 py-3 outline-none transition focus:border-moss"
              name="username"
              placeholder="Username"
              required
            />
            {mode === "register" ? (
              <>
                <input
                  className="w-full rounded-2xl border border-slate/20 bg-white px-4 py-3 outline-none transition focus:border-moss"
                  name="email"
                  placeholder="Email"
                  required
                  type="email"
                />
                <input
                  className="w-full rounded-2xl border border-slate/20 bg-white px-4 py-3 outline-none transition focus:border-moss"
                  name="full_name"
                  placeholder="Full name"
                />
              </>
            ) : null}
            <input
              className="w-full rounded-2xl border border-slate/20 bg-white px-4 py-3 outline-none transition focus:border-moss"
              name="password"
              placeholder="Password"
              required
              type="password"
            />
            <button
              className="w-full rounded-2xl bg-gradient-to-r from-ink via-moss to-ember px-4 py-3 text-sm font-semibold text-paper transition hover:opacity-95"
              disabled={loading}
              type="submit"
            >
              {loading ? "Working..." : mode === "login" ? "Enter Console" : "Create Account"}
            </button>
            {error ? <p className="rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p> : null}
          </form>
        </section>
      </div>
    </main>
  );
}
