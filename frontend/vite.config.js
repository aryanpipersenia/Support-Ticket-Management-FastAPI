import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The dev server proxies every ``/api`` request to the FastAPI backend so the
// browser only ever talks to one origin (no CORS friction in development).
// Point VITE_API_BASE at a full URL if you prefer hitting the API directly.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
