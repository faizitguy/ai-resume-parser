import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The API runs on 8010 (port 8000 is commonly taken). In dev, Vite proxies
// /api → the backend so the browser stays same-origin (no CORS dance).
const API_TARGET = process.env.VITE_API_TARGET || "http://localhost:8010";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": { target: API_TARGET, changeOrigin: true },
      "/docs": { target: API_TARGET, changeOrigin: true },
      "/openapi.json": { target: API_TARGET, changeOrigin: true },
    },
  },
  build: { outDir: "dist" },
});
