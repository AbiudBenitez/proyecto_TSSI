import { useEffect, useState } from "react";
import { api } from "./api";
import ClassifyForm from "./components/ClassifyForm";
import Header from "./components/Header";
import HistoryPanel from "./components/HistoryPanel";
import ResultCard from "./components/ResultCard";
import type { ClassifyResponse, HealthStatus } from "./types";

export default function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [result, setResult] = useState<ClassifyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth(null));
  }, []);

  const onResult = (res: ClassifyResponse) => {
    setResult(res);
    setError(null);
    setRefreshTick((t) => t + 1);
  };

  const onError = (msg: string) => {
    setError(msg);
  };

  return (
    <div className="min-h-screen flex flex-col">
      <Header health={health} />

      <main className="flex-1 max-w-6xl w-full mx-auto px-6 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-6">
            <ClassifyForm
              disabled={health !== null && !health.model_loaded}
              onResult={onResult}
              onError={onError}
            />

            {error && (
              <div className="rounded-xl border border-rose-200 bg-rose-50 text-rose-700 px-4 py-3 text-sm">
                <strong className="font-semibold">Error:</strong> {error}
              </div>
            )}

            {result && <ResultCard result={result} />}

            {!result && !error && (
              <div className="rounded-2xl border border-dashed border-slate-300 bg-white/60 p-10 text-center">
                <div className="mx-auto h-12 w-12 rounded-full bg-brand-50 flex items-center justify-center text-brand-600 mb-3">
                  <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                    <polyline points="14 2 14 8 20 8" />
                    <line x1="16" y1="13" x2="8" y2="13" />
                    <line x1="16" y1="17" x2="8" y2="17" />
                  </svg>
                </div>
                <p className="text-slate-600 font-medium">Listo para clasificar</p>
                <p className="text-sm text-slate-500 mt-1">
                  Ingresa un documento o selecciona un ejemplo para ver el resultado.
                </p>
              </div>
            )}
          </div>

          <div className="lg:col-span-1">
            <HistoryPanel refreshTick={refreshTick} />
          </div>
        </div>
      </main>

      <footer className="border-t border-slate-200 bg-white/60">
        <div className="max-w-6xl mx-auto px-6 py-4 text-xs text-slate-500 flex items-center justify-between flex-wrap gap-2">
          <span>
            SI-CAD v1.0 — FIME UANL — Laboratorio de Temas Selectos de los Sistemas Inteligentes
          </span>
          <span className="mono">
            {health?.app_env ?? "—"}
          </span>
        </div>
      </footer>
    </div>
  );
}
