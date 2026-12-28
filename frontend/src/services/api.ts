import type { Plan, Trip, Place } from "../types";
export function normalizeApiBase(value?: string): string {
  const configured = value?.trim().replace(/\/+$/, "") ?? "";
  if (!configured) return "/api";
  return configured.endsWith("/api") ? configured : configured + "/api";
}
const base = normalizeApiBase(import.meta.env?.VITE_API_BASE_URL);
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(base + path, init);
  const body = await res.json().catch(() => null);
  if (!res.ok || !body)
    throw new Error(
      body?.detail ??
        (res.status === 400
          ? "Check the locations, departure and load."
          : "Service unavailable. Please try again."),
    );
  return body;
}
export const search = (q: string, signal: AbortSignal) =>
  request<Place[]>("/places/?q=" + encodeURIComponent(q), { signal });
export const compare = (trip: Trip) =>
  request<Plan>("/routes/plan/", {
    method: "POST",
    body: JSON.stringify(trip),
    headers: { "Content-Type": "application/json" },
  });
export const health = () => request<{ status: string }>("/health/");
