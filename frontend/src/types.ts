/**
 * Tipos compartidos con la API SI-CAD.
 * Deben mantenerse alineados con los Pydantic schemas del backend.
 */

export interface Category {
  id: number;
  code: string;
  name: string;
  description: string | null;
}

export interface ClassifyResponse {
  prediction_id: string;
  category: string;
  category_name: string;
  confidence: number;
  probabilities: Record<string, number>;
  model_version: string;
  processed_at: string;
}

export interface Prediction {
  id: string;
  document_id: string;
  category_code: string;
  category_name: string;
  confidence: number;
  probabilities: Record<string, number> | null;
  model_version: string;
  created_at: string;
}

export interface PredictionDetail extends Prediction {
  /** Texto original del documento (sólo se devuelve en el endpoint detalle). */
  text: string;
  text_hash: string;
  source: string;
}

export interface PredictionList {
  items: Prediction[];
  total: number;
  limit: number;
  offset: number;
}

export interface HealthStatus {
  status: string;
  app_name: string;
  app_env: string;
  model_loaded: boolean;
  model_version: string | null;
}

export interface ApiError {
  error: string;
  message: string;
  details?: unknown;
}
