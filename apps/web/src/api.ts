/* Typed API client for the FaceSynth backend. */

export type Json = Record<string, any>;

export interface RunSummary {
  run_id: string;
  created_at: string;
  protocol: string;
  dataset_id: string;
  source_key?: string;
  model_id: string;
  stub: boolean;
  target_far: number;
  tau: number;
  far: number;
  frr: number;
  auc: number;
  eer: number;
  review_rate: number;
  false_accepts: number;
  false_rejects: number;
}

export interface ImageItem {
  image_id: string;
  identity: string;
  split: string;
  ethnicity: string;
  width: number;
  height: number;
  url: string;
}

export interface ErrorItem {
  pair_id: string;
  kind: string;
  same_identity: boolean;
  identity_a: string;
  identity_b: string;
  ethnicity_a?: string;
  ethnicity_b?: string;
  slice?: string;
  image_a: string;
  image_b: string;
  image_a_url: string;
  image_b_url: string;
  score: number;
  margin_to_tau?: number;
  decision: string;
  error_type: string;
  review?: ReviewRecord | null;
}

export interface ReviewRecord {
  run_id: string;
  pair_id: string;
  error_type: string;
  decision: string;
  note: string;
  reviewer: string;
  created_at: string;
  updated_at: string;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...init
  });
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const payload = await response.json();
      if (payload && payload.detail) detail = String(payload.detail);
    } catch {
      /* keep status text */
    }
    throw new Error(detail);
  }
  return (await response.json()) as T;
}

export function listRuns(): Promise<{ runs: RunSummary[] }> {
  return request("/api/v1/runs");
}

export function getRun(runId: string): Promise<{ run_id: string; run: Json; metrics: Json; reviews: Json; has_identification: boolean; has_manifest: boolean }> {
  return request(`/api/v1/runs/${encodeURIComponent(runId)}`);
}

export function getImages(runId: string): Promise<{ run_id: string; images: ImageItem[] }> {
  return request(`/api/v1/runs/${encodeURIComponent(runId)}/images`);
}

export function getErrors(runId: string, kind: string, limit = 60): Promise<{ run_id: string; kind: string; total: number; returned: number; items: ErrorItem[] }> {
  return request(`/api/v1/runs/${encodeURIComponent(runId)}/errors?kind=${encodeURIComponent(kind)}&limit=${limit}`);
}

export function getIdentification(runId: string): Promise<Json> {
  return request(`/api/v1/runs/${encodeURIComponent(runId)}/identification`);
}

export function getDatasets(): Promise<{ sources: Json[] }> {
  return request("/api/v1/datasets");
}

export function verify(payload: { run_id: string; image_id_a: string; image_id_b: string; use_quality?: boolean }): Promise<Json> {
  return request("/api/v1/verify", { method: "POST", body: JSON.stringify(payload) });
}

export function identify(payload: { run_id: string; image_id: string; top_k?: number; use_quality?: boolean }): Promise<Json> {
  return request("/api/v1/identify", { method: "POST", body: JSON.stringify(payload) });
}

export function listReviews(runId: string): Promise<{ reviews: ReviewRecord[]; summary: Json }> {
  return request(`/api/v1/reviews?run_id=${encodeURIComponent(runId)}`);
}

export function submitReview(payload: { run_id: string; pair_id: string; decision: string; note?: string; error_type?: string }): Promise<{ review: ReviewRecord; summary: Json }> {
  return request("/api/v1/reviews", { method: "POST", body: JSON.stringify(payload) });
}
