import type { Answer, CleanResult, Dashboard, Dataset, Insight, Profile } from "./types";

const BASE = "/api";

export type Filters = Record<"category" | "region" | "start" | "end", string>;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, init);
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") message = body.detail;
    } catch {
      /* response had no JSON body */
    }
    throw new Error(message);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  listDatasets: () => request<Dataset[]>("/datasets"),

  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<Dataset>("/datasets/upload", { method: "POST", body: form });
  },

  profile: (id: string) => request<Profile>(`/datasets/${id}/profile`),

  clean: (id: string) => request<CleanResult>(`/datasets/${id}/clean`, { method: "POST" }),

  dashboard: (id: string, filters: Filters) => {
    const params = new URLSearchParams(Object.fromEntries(Object.entries(filters).filter(([, v]) => v)));
    return request<Dashboard>(`/datasets/${id}/dashboard?${params.toString()}`);
  },

  insights: (id: string) => request<{ insights: Insight[] }>(`/datasets/${id}/insights`),

  ask: (id: string, question: string) =>
    request<Answer>(`/datasets/${id}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    }),

  remove: (id: string) => request<void>(`/datasets/${id}`, { method: "DELETE" }),

  cleanedUrl: (id: string, fmt: "csv" | "xlsx") => `${BASE}/datasets/${id}/cleaned?fmt=${fmt}`,
};
