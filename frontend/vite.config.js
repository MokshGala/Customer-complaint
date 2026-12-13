import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In production Django serves dist/ through WhiteNoise under /static/.
// In dev, Vite runs on :5173 and forwards /api to Django on :8000.
export default defineConfig(({ command }) => ({
  plugins: [react()],
  base: command === "build" ? "/static/" : "/",
  server: {
    port: 5173,
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
}));
