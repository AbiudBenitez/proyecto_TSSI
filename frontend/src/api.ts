/**
 * Cliente HTTP delgado contra la API SI-CAD.
 * Maneja errores de forma uniforme devolviendo `ApiError` tipado.
 */
import type {
  ApiError,
  Category,
  ClassifyResponse,
  HealthStatus,
  PredictionDetail,
  PredictionList,
} from "./types";

const BASE = "";  // proxy de Vite redirige /api → :8000 en dev

class ApiException extends Error {
  public readonly payload: ApiError;
  public readonly status: number;

  constructor(status: number, payload: ApiError) {
    super(payload.message || "Error en la API");
    this.status = status;
    this.payload = payload;
  }
}

async function parseError(resp: Response): Promise<ApiError> {
  try {
    const data = await resp.json();
    if (data && typeof data === "object" && "message" in data) {
      return data as ApiError;
    }
    return { error: "unknown", message: `HTTP ${resp.status}`, details: data };
  } catch {
    return { error: "unknown", message: `HTTP ${resp.status}` };
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!resp.ok) {
    const err = await parseError(resp);
    throw new ApiException(resp.status, err);
  }
  return (await resp.json()) as T;
}

// ── Endpoints ─────────────────────────────────────────────────

export const api = {
  health: () => request<HealthStatus>("/health"),

  categories: () => request<Category[]>("/api/v1/categories"),

  classifyText: (text: string) =>
    request<ClassifyResponse>("/api/v1/classify", {
      method: "POST",
      body: JSON.stringify({ text }),
    }),

  classifyFile: async (file: File): Promise<ClassifyResponse> => {
    const formData = new FormData();
    formData.append("file", file);
    const resp = await fetch(`${BASE}/api/v1/classify/file`, {
      method: "POST",
      body: formData,
    });
    if (!resp.ok) {
      const err = await parseError(resp);
      throw new ApiException(resp.status, err);
    }
    return (await resp.json()) as ClassifyResponse;
  },

  predictions: (limit = 10, offset = 0) =>
    request<PredictionList>(`/api/v1/predictions?limit=${limit}&offset=${offset}`),

  getPrediction: (id: string) =>
    request<PredictionDetail>(`/api/v1/predictions/${encodeURIComponent(id)}`),
};

export { ApiException };
