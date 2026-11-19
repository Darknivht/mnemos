import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// Phase 0: development tooling only. The dev server proxies /api to the
// backend so the browser never needs the backend origin hardcoded, and
// no server-side secret is ever part of this bundle.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./vitest.setup.ts"],
    include: ["src/**/*.test.{ts,tsx}"],
  },
});
