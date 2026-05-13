import { useEffect, useState } from "react";
import { api, ApiException } from "../api";
import type { Prediction } from "../types";
import PredictionModal from "./PredictionModal";

interface Props {
  refreshTick: number; // cambia cada vez que se clasifica algo nuevo
}

const BADGE_COLORS: Record<string, string> = {
  CONTABLE: "bg-emerald-100 text-emerald-700",
  TECNICO: "bg-sky-100 text-sky-700",
  SOPORTE: "bg-amber-100 text-amber-700",
  ADMINISTRATIVO: "bg-violet-100 text-violet-700",
};

function relativeTime(iso: string): string {
  const date = new Date(iso);
  const diff = Date.now() - date.getTime();
  const s = Math.floor(diff / 1000);
  if (s < 60) return `hace ${s}s`;
  const m = Math.floor(s / 60);
  if (m < 60) return `hace ${m}m`;
  const h = Math.floor(m / 60);
  if (h < 24) return `hace ${h}h`;
  return date.toLocaleDateString("es-MX");
}

export default function HistoryPanel({ refreshTick }: Props) {
  const [items, setItems] = useState<Prediction[]>([]);
  const [total, setTotal] = useState(0);
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  // ID de la predicción seleccionada para mostrar en el modal (null = cerrado).
  const [selectedId, setSelectedId] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      setLoading(true);
      try {
        const res = await api.predictions(10, 0);
        if (!cancelled) {
          setItems(res.items);
          setTotal(res.total);
          setErr(null);
        }
      } catch (e) {
        if (!cancelled) {
          setErr(e instanceof ApiException ? e.message : "Error cargando historial");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    load();
    return () => {
      cancelled = true;
    };
  }, [refreshTick]);

  return (
    <aside className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-slate-800">Historial</h2>
        <span className="text-xs text-slate-500">
          {loading ? "cargando…" : `${total} predicciones`}
        </span>
      </div>

      {err && (
        <p className="text-sm text-rose-600 bg-rose-50 border border-rose-200 rounded-lg p-3">
          {err}
        </p>
      )}

      {!err && items.length === 0 && !loading && (
        <p className="text-sm text-slate-500 py-8 text-center">
          Todavía no hay predicciones. Clasifica tu primer documento arriba.
        </p>
      )}

      <ul className="space-y-2 max-h-[520px] overflow-y-auto pr-1">
        {items.map((p) => {
          const badge = BADGE_COLORS[p.category_code] ?? "bg-slate-100 text-slate-700";
          return (
            <li key={p.id}>
              <button
                type="button"
                onClick={() => setSelectedId(p.id)}
                aria-label={`Ver detalle de la predicción ${p.id.slice(0, 8)}`}
                className="w-full text-left rounded-lg border border-slate-200 px-3 py-2 hover:border-brand-300 hover:bg-brand-50/40 hover:shadow-sm focus:outline-none focus:ring-2 focus:ring-brand-300 focus:border-brand-300 transition cursor-pointer"
              >
                <div className="flex items-center justify-between gap-2">
                  <span
                    className={`text-xs px-2 py-0.5 rounded-full font-medium ${badge}`}
                  >
                    {p.category_code}
                  </span>
                  <span className="mono text-xs text-slate-500">
                    {(p.confidence * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="flex items-center justify-between text-xs text-slate-500 mt-1.5">
                  <span className="mono">{p.id.slice(0, 8)}…</span>
                  <span>{relativeTime(p.created_at)}</span>
                </div>
              </button>
            </li>
          );
        })}
      </ul>

      <PredictionModal
        predictionId={selectedId}
        onClose={() => setSelectedId(null)}
      />
    </aside>
  );
}
