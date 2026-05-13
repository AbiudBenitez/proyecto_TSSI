import { useEffect, useRef, useState } from "react";
import { api, ApiException } from "../api";
import type { PredictionDetail } from "../types";

interface Props {
  /** ID de la predicción a mostrar; si es null el modal está cerrado. */
  predictionId: string | null;
  onClose: () => void;
}

const CATEGORY_COLORS: Record<
  string,
  { bg: string; text: string; bar: string; chip: string }
> = {
  CONTABLE: {
    bg: "bg-emerald-50 border-emerald-200",
    text: "text-emerald-700",
    bar: "bg-emerald-500",
    chip: "bg-emerald-100 text-emerald-700",
  },
  TECNICO: {
    bg: "bg-sky-50 border-sky-200",
    text: "text-sky-700",
    bar: "bg-sky-500",
    chip: "bg-sky-100 text-sky-700",
  },
  SOPORTE: {
    bg: "bg-amber-50 border-amber-200",
    text: "text-amber-700",
    bar: "bg-amber-500",
    chip: "bg-amber-100 text-amber-700",
  },
  ADMINISTRATIVO: {
    bg: "bg-violet-50 border-violet-200",
    text: "text-violet-700",
    bar: "bg-violet-500",
    chip: "bg-violet-100 text-violet-700",
  },
};

const FALLBACK = {
  bg: "bg-slate-50 border-slate-200",
  text: "text-slate-700",
  bar: "bg-slate-500",
  chip: "bg-slate-100 text-slate-700",
};

function Pct({ value }: { value: number }) {
  return <span className="mono tabular-nums">{(value * 100).toFixed(1)}%</span>;
}

export default function PredictionModal({ predictionId, onClose }: Props) {
  const [detail, setDetail] = useState<PredictionDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const closeBtnRef = useRef<HTMLButtonElement>(null);

  // Carga del detalle cuando cambia el id seleccionado.
  useEffect(() => {
    if (!predictionId) {
      setDetail(null);
      setErr(null);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setErr(null);
    setDetail(null);

    api
      .getPrediction(predictionId)
      .then((d) => {
        if (!cancelled) setDetail(d);
      })
      .catch((e) => {
        if (!cancelled) {
          setErr(e instanceof ApiException ? e.message : "Error cargando la predicción");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [predictionId]);

  // Cerrar con tecla Escape + bloquear scroll del body cuando está abierto.
  useEffect(() => {
    if (!predictionId) return;

    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);

    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    // Foco accesible en el botón de cerrar.
    closeBtnRef.current?.focus();

    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = prevOverflow;
    };
  }, [predictionId, onClose]);

  if (!predictionId) return null;

  const colors = detail ? CATEGORY_COLORS[detail.category_code] ?? FALLBACK : FALLBACK;
  const sortedProbs = detail?.probabilities
    ? Object.entries(detail.probabilities).sort((a, b) => b[1] - a[1])
    : [];

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="prediction-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-sm animate-fadein"
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl max-h-[90vh] bg-white rounded-2xl shadow-xl border border-slate-200 overflow-hidden flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-4 px-6 py-4 border-b border-slate-200">
          <div className="min-w-0">
            <p className="text-xs uppercase tracking-wide text-slate-500 font-medium">
              Detalle de predicción
            </p>
            <h2
              id="prediction-modal-title"
              className="text-lg font-semibold text-slate-800 mono truncate"
              title={predictionId}
            >
              {predictionId}
            </h2>
          </div>
          <button
            ref={closeBtnRef}
            type="button"
            onClick={onClose}
            aria-label="Cerrar"
            className="shrink-0 rounded-lg w-9 h-9 flex items-center justify-center text-slate-500 hover:bg-slate-100 hover:text-slate-700 transition"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 20 20"
              fill="currentColor"
              className="w-5 h-5"
            >
              <path
                fillRule="evenodd"
                d="M4.28 4.22a.75.75 0 011.06 0L10 8.94l4.66-4.72a.75.75 0 111.07 1.05L11.06 10l4.67 4.73a.75.75 0 11-1.07 1.05L10 11.06l-4.66 4.72a.75.75 0 11-1.07-1.05L8.94 10 4.28 5.27a.75.75 0 010-1.05z"
                clipRule="evenodd"
              />
            </svg>
          </button>
        </div>

        {/* Body — scroll interno */}
        <div className="overflow-y-auto px-6 py-5 space-y-5">
          {loading && (
            <p className="text-sm text-slate-500 py-12 text-center">Cargando…</p>
          )}

          {err && !loading && (
            <p className="text-sm text-rose-600 bg-rose-50 border border-rose-200 rounded-lg p-3">
              {err}
            </p>
          )}

          {detail && !loading && (
            <>
              {/* Categoría + confianza */}
              <section
                className={`rounded-xl border ${colors.bg} px-5 py-4 flex items-start justify-between flex-wrap gap-3`}
              >
                <div>
                  <p className="text-xs uppercase tracking-wide text-slate-500 font-medium">
                    Categoría
                  </p>
                  <h3 className={`text-2xl font-bold mt-1 ${colors.text}`}>
                    {detail.category_name}
                  </h3>
                  <p className="mono text-xs text-slate-500 mt-1">
                    {detail.category_code}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-xs uppercase tracking-wide text-slate-500 font-medium">
                    Confianza
                  </p>
                  <p className={`text-3xl font-bold mt-1 ${colors.text}`}>
                    <Pct value={detail.confidence} />
                  </p>
                </div>
              </section>

              {/* Texto del documento */}
              <section>
                <p className="text-xs uppercase tracking-wide text-slate-500 font-medium mb-2">
                  Texto clasificado
                </p>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 max-h-60 overflow-y-auto">
                  <p className="text-sm text-slate-700 whitespace-pre-wrap break-words">
                    {detail.text}
                  </p>
                </div>
              </section>

              {/* Distribución */}
              {sortedProbs.length > 0 && (
                <section>
                  <p className="text-xs uppercase tracking-wide text-slate-500 font-medium mb-2">
                    Distribución de probabilidades
                  </p>
                  <div className="space-y-2">
                    {sortedProbs.map(([code, prob]) => {
                      const c = CATEGORY_COLORS[code] ?? FALLBACK;
                      const active = code === detail.category_code;
                      return (
                        <div key={code} className="flex items-center gap-3">
                          <span
                            className={`mono w-32 text-xs ${
                              active ? c.text + " font-semibold" : "text-slate-500"
                            }`}
                          >
                            {code}
                          </span>
                          <div className="flex-1 h-2 rounded-full bg-slate-100 overflow-hidden">
                            <div
                              className={`h-full rounded-full ${c.bar} transition-all`}
                              style={{ width: `${Math.max(prob * 100, 0.5)}%` }}
                            />
                          </div>
                          <span
                            className={`mono text-xs w-14 text-right ${
                              active ? c.text + " font-semibold" : "text-slate-500"
                            }`}
                          >
                            <Pct value={prob} />
                          </span>
                        </div>
                      );
                    })}
                  </div>
                </section>
              )}

              {/* Metadatos */}
              <section className="grid grid-cols-2 gap-x-6 gap-y-2 text-xs text-slate-600 pt-2 border-t border-slate-200">
                <div>
                  <p className="text-slate-400 uppercase tracking-wide">Modelo</p>
                  <p className="mono">{detail.model_version}</p>
                </div>
                <div>
                  <p className="text-slate-400 uppercase tracking-wide">Origen</p>
                  <p className="mono">{detail.source}</p>
                </div>
                <div className="col-span-2">
                  <p className="text-slate-400 uppercase tracking-wide">
                    Documento
                  </p>
                  <p className="mono break-all">{detail.document_id}</p>
                </div>
                <div className="col-span-2">
                  <p className="text-slate-400 uppercase tracking-wide">
                    Hash del texto
                  </p>
                  <p className="mono break-all">{detail.text_hash}</p>
                </div>
                <div className="col-span-2">
                  <p className="text-slate-400 uppercase tracking-wide">
                    Procesado
                  </p>
                  <p>{new Date(detail.created_at).toLocaleString("es-MX")}</p>
                </div>
              </section>
            </>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-slate-200 bg-slate-50 flex justify-end">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm font-medium rounded-lg bg-white border border-slate-300 text-slate-700 hover:bg-slate-100 transition"
          >
            Cerrar
          </button>
        </div>
      </div>
    </div>
  );
}
