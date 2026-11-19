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
      },
      "/health": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          supabase: ["@supabase/supabase-js"],
          react: ["react", "react-dom", "react-router-dom"],
        },
      },
    },
  },
  test: {
    environment: "jsdom",
    // Node 26 defines an experimental localStorage global that shadows
    // jsdom's implementation; give jsdom a real URL so its storage works.
    environmentOptions: {
      jsdom: { url: "http://localhost/" },
    },
    setupFiles: ["./vitest.setup.ts"],
    include: ["src/**/*.test.{ts,tsx}"],
  },
});
