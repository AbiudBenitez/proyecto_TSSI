import type { HealthStatus } from "../types";

interface Props {
  health: HealthStatus | null;
}

export default function Header({ health }: Props) {
  const online = health?.status === "ok";
  const modelOk = !!health?.model_loaded;

  return (
    <header className="bg-white border-b border-slate-200">
      <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-brand-500 to-brand-700 flex items-center justify-center text-white font-bold shadow-sm">
            SI
          </div>
          <div>
            <h1 className="font-semibold text-slate-900 leading-tight">SI-CAD</h1>
            <p className="text-xs text-slate-500 leading-tight">
              Clasificación Automática de Datos y Documentos
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3 text-xs">
          <span
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border ${
              online
                ? "bg-emerald-50 border-emerald-200 text-emerald-700"
                : "bg-rose-50 border-rose-200 text-rose-700"
            }`}
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                online ? "bg-emerald-500" : "bg-rose-500"
              } animate-pulse`}
            />
            API {online ? "en línea" : "sin conexión"}
          </span>

          {health && (
            <span
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border ${
                modelOk
                  ? "bg-brand-50 border-brand-200 text-brand-700"
                  : "bg-amber-50 border-amber-200 text-amber-700"
              }`}
            >
              {modelOk ? (
                <>Modelo {health.model_version}</>
              ) : (
                <>Modelo no cargado</>
              )}
            </span>
          )}

          <a
            href="/docs"
            target="_blank"
            rel="noopener noreferrer"
            className="text-slate-600 hover:text-brand-700 font-medium"
          >
            API Docs ↗
          </a>
        </div>
      </div>
    </header>
  );
}
