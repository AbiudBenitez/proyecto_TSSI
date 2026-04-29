import type { ClassifyResponse } from "../types";

interface Props {
  result: ClassifyResponse;
}

// Color por categoría (el halo principal del card cambia según la predicción).
const CATEGORY_COLORS: Record<string, { bg: string; text: string; bar: string }> = {
  CONTABLE: {
    bg: "bg-emerald-50 border-emerald-200",
    text: "text-emerald-700",
    bar: "bg-emerald-500",
  },
  TECNICO: {
    bg: "bg-sky-50 border-sky-200",
    text: "text-sky-700",
    bar: "bg-sky-500",
  },
  SOPORTE: {
    bg: "bg-amber-50 border-amber-200",
    text: "text-amber-700",
    bar: "bg-amber-500",
  },
  ADMINISTRATIVO: {
    bg: "bg-violet-50 border-violet-200",
    text: "text-violet-700",
    bar: "bg-violet-500",
  },
};

function Pct({ value }: { value: number }) {
  return <span className="mono tabular-nums">{(value * 100).toFixed(1)}%</span>;
}

export default function ResultCard({ result }: Props) {
  const colors = CATEGORY_COLORS[result.category] ?? {
    bg: "bg-slate-50 border-slate-200",
    text: "text-slate-700",
    bar: "bg-slate-500",
  };

  const sorted = Object.entries(result.probabilities).sort((a, b) => b[1] - a[1]);

  return (
    <section className={`rounded-2xl border ${colors.bg} p-6 shadow-sm transition`}>
      <div className="flex items-start justify-between flex-wrap gap-3">
        <div>
          <p className="text-xs uppercase tracking-wide text-slate-500 font-medium">
            Categoría predicha
          </p>
          <h3 className={`text-3xl font-bold mt-1 ${colors.text}`}>
            {result.category_name}
          </h3>
          <p className="mono text-xs text-slate-500 mt-1">{result.category}</p>
        </div>

        <div className="text-right">
          <p className="text-xs uppercase tracking-wide text-slate-500 font-medium">
            Confianza
          </p>
          <p className={`text-4xl font-bold mt-1 ${colors.text}`}>
            <Pct value={result.confidence} />
          </p>
        </div>
      </div>

      <div className="mt-6 space-y-3">
        <p className="text-xs uppercase tracking-wide text-slate-500 font-medium">
          Distribución de probabilidades
        </p>
        {sorted.map(([code, prob]) => {
          const c = CATEGORY_COLORS[code] ?? colors;
          const active = code === result.category;
          return (
            <div key={code} className="flex items-center gap-3">
              <span
                className={`mono w-32 text-xs ${
                  active ? c.text + " font-semibold" : "text-slate-500"
                }`}
              >
                {code}
              </span>
              <div className="flex-1 h-2 rounded-full bg-white overflow-hidden">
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

      <div className="mt-5 pt-4 border-t border-white/50 flex flex-wrap gap-x-6 gap-y-1 text-xs text-slate-500">
        <span>
          Modelo: <span className="mono">{result.model_version}</span>
        </span>
        <span>
          Predicción: <span className="mono">{result.prediction_id.slice(0, 8)}…</span>
        </span>
        <span>Procesado: {new Date(result.processed_at).toLocaleString("es-MX")}</span>
      </div>
    </section>
  );
}
