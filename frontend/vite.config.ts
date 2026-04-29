import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Vite + React. Proxy a la API en desarrollo para evitar CORS:
// todo lo que vaya a /api/* o /health se reenvía al backend FastAPI.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/health": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
