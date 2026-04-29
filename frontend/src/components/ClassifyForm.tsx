import { useRef, useState } from "react";
import { api, ApiException } from "../api";
import type { ClassifyResponse } from "../types";

interface Props {
  disabled?: boolean;
  onResult: (res: ClassifyResponse) => void;
  onError: (msg: string) => void;
}

const SAMPLES: Array<{ label: string; text: string }> = [
  {
    label: "Factura",
    text: "Factura n.º 3245 emitida al cliente ACME S.A. por concepto de servicios profesionales. Subtotal: $12,500.00. IVA 16%: $2,000.00. Total: $14,500.00. Fecha: 18/04/2026.",
  },
  {
    label: "Reporte técnico",
    text: "Reporte técnico: se detectó saturación de hilos en el servidor prod-web-01. Latencia promedio subió a 1,850 ms y CPU al 94%. Se recomienda escalar horizontalmente el clúster.",
  },
  {
    label: "Ticket de soporte",
    text: "Buenos días, no puedo iniciar sesión en la plataforma. El sistema muestra el error 'Authentication failed'. Ya limpié las cookies pero el problema persiste. Mi matrícula es 1904987.",
  },
  {
    label: "Oficio administrativo",
    text: "Oficio 45/2026: se comunica al personal que a partir del 28/04/2026 el horario laboral será de 08:00 a 17:00 horas. Favor de tomar las medidas necesarias. Atentamente.",
  },
];

export default function ClassifyForm({ disabled, onResult, onError }: Props) {
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const submitText = async () => {
    if (!text.trim()) {
      onError("Ingresa al menos un carácter de texto.");
      return;
    }
    setLoading(true);
    try {
      const res = await api.classifyText(text);
      onResult(res);
    } catch (err) {
      onError(err instanceof ApiException ? err.message : "Error desconocido");
    } finally {
      setLoading(false);
    }
  };

  const submitFile = async (file: File) => {
    setLoading(true);
    try {
      const res = await api.classifyFile(file);
      onResult(res);
    } catch (err) {
      onError(err instanceof ApiException ? err.message : "Error desconocido");
    } finally {
      setLoading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  };

  return (
    <section className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-slate-800">Clasificar documento</h2>
        <span className="mono text-xs text-slate-400">{text.length} / 50,000 chars</span>
      </div>

      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Pega el texto del documento aquí o selecciona un ejemplo…"
        rows={9}
        disabled={disabled || loading}
        maxLength={50_000}
        className="w-full rounded-xl border border-slate-300 bg-slate-50 p-4 text-sm leading-relaxed focus:outline-none focus:ring-2 focus:ring-brand-500 focus:bg-white transition resize-y"
      />

      <div className="flex flex-wrap items-center gap-2 mt-3">
        <span className="text-xs text-slate-500 mr-1">Ejemplos:</span>
        {SAMPLES.map((s) => (
          <button
            key={s.label}
            type="button"
            onClick={() => setText(s.text)}
            disabled={disabled || loading}
            className="text-xs px-3 py-1 rounded-full border border-slate-200 bg-slate-50 hover:bg-brand-50 hover:border-brand-300 hover:text-brand-700 transition disabled:opacity-50"
          >
            {s.label}
          </button>
        ))}
      </div>

      <div className="mt-5 flex flex-col sm:flex-row gap-3 items-stretch">
        <button
          type="button"
          onClick={submitText}
          disabled={disabled || loading || !text.trim()}
          className="flex-1 inline-flex items-center justify-center gap-2 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:bg-slate-300 disabled:cursor-not-allowed text-white font-medium px-5 py-3 transition shadow-sm"
        >
          {loading ? (
            <>
              <span className="inline-block h-4 w-4 rounded-full border-2 border-white/40 border-t-white animate-spin" />
              Clasificando…
            </>
          ) : (
            <>Clasificar texto</>
          )}
        </button>

        <label
          className={`flex-1 inline-flex items-center justify-center gap-2 rounded-xl border border-dashed border-slate-300 bg-slate-50 hover:border-brand-400 hover:bg-brand-50 px-5 py-3 text-sm text-slate-700 transition cursor-pointer ${
            disabled || loading ? "opacity-50 cursor-not-allowed" : ""
          }`}
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
            <polyline points="17 8 12 3 7 8" />
            <line x1="12" y1="3" x2="12" y2="15" />
          </svg>
          <span>Subir archivo .txt / .md</span>
          <input
            ref={fileRef}
            type="file"
            accept=".txt,.md,text/plain,text/markdown"
            className="hidden"
            disabled={disabled || loading}
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) submitFile(file);
            }}
          />
        </label>
      </div>
    </section>
  );
}
