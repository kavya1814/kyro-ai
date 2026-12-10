import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Local dev: Vite proxies /api and /health to the FastAPI backend on :8000,
// so no CORS or hardcoded URLs are needed. In production the built frontend
// is served by FastAPI itself (same origin), or set VITE_API_BASE_URL when
// deploying the frontend as a separate Render static site.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
      "/health": "http://localhost:8000",
    },
  },
});
