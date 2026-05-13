"use client";

import { createContext, useContext, useEffect, useMemo, useState } from "react";

import { apiFetch } from "@/lib/api";
import { AuthUser } from "@/lib/types";

type AuthContextValue = {
  token: string | null;
  user: AuthUser | null;
  loading: boolean;
  isAuthenticated: boolean;
  login: (token: string, user: AuthUser) => void;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);
const TOKEN_KEY = "pothole-auth-token";
const USER_KEY = "pothole-auth-user";

function readTokenPayload(token: string): { exp?: number } | null {
  try {
    const [, payload] = token.split(".");
    if (!payload) return null;
    return JSON.parse(window.atob(payload.replace(/-/g, "+").replace(/_/g, "/")));
  } catch {
    return null;
  }
}

function isTokenExpired(token: string) {
  const payload = readTokenPayload(token);
  if (!payload?.exp) return false;
  return Date.now() >= payload.exp * 1000;
}

function clearStoredAuth() {
  window.sessionStorage.removeItem(TOKEN_KEY);
  window.sessionStorage.removeItem(USER_KEY);
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const storedToken = window.sessionStorage.getItem(TOKEN_KEY);
    const storedUser = window.sessionStorage.getItem(USER_KEY);
    if (storedToken && !isTokenExpired(storedToken)) setToken(storedToken);
    if (storedUser && storedToken && !isTokenExpired(storedToken)) setUser(JSON.parse(storedUser));
    if (storedToken && isTokenExpired(storedToken)) clearStoredAuth();
    setLoading(false);
  }, []);

  useEffect(() => {
    if (!token) return;
    if (isTokenExpired(token)) {
      clearStoredAuth();
      setToken(null);
      setUser(null);
      return;
    }
    apiFetch<AuthUser>("/api/auth/me", {}, token)
      .then((payload) => setUser(payload))
      .catch(() => {
        clearStoredAuth();
        setToken(null);
        setUser(null);
      });
  }, [token]);

  useEffect(() => {
    if (!token) return;
    const interval = window.setInterval(() => {
      if (isTokenExpired(token)) {
        clearStoredAuth();
        setToken(null);
        setUser(null);
      }
    }, 30000);
    return () => window.clearInterval(interval);
  }, [token]);

  useEffect(() => {
    const handleAuthExpired = () => {
      clearStoredAuth();
      setToken(null);
      setUser(null);
    };
    window.addEventListener("pothole-auth-expired", handleAuthExpired);
    return () => window.removeEventListener("pothole-auth-expired", handleAuthExpired);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      token,
      user,
      loading,
      isAuthenticated: Boolean(token && user),
      login: (nextToken, nextUser) => {
        window.sessionStorage.setItem(TOKEN_KEY, nextToken);
        window.sessionStorage.setItem(USER_KEY, JSON.stringify(nextUser));
        setToken(nextToken);
        setUser(nextUser);
      },
      logout: () => {
        clearStoredAuth();
        setToken(null);
        setUser(null);
      }
    }),
    [loading, token, user]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return value;
}
