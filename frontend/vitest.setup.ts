// Testing Library cleanup between tests (Vitest does not do this globally).
import { cleanup } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";
import { afterEach, vi } from "vitest";

// Tests must be deterministic regardless of the developer's real .env.local.
// Force the "unconfigured" Supabase state so component tests never depend on
// live credentials (and never make real network calls).
vi.stubEnv("VITE_SUPABASE_URL", "");
vi.stubEnv("VITE_SUPABASE_ANON_KEY", "");

// Node ≥25 defines an experimental `localStorage` global (undefined without
// --localstorage-file). Vitest's jsdom environment skips window keys that
// already exist on the Node global, so jsdom's real Storage never gets
// exposed. Remove the shadow and re-define it from the jsdom window.
// (jsdom instance is exposed by Vitest as globalThis.jsdom.)
const jsdomWindow = (globalThis as { jsdom?: { window: Window } }).jsdom?.window;
if (jsdomWindow && typeof globalThis.localStorage === "undefined") {
  for (const key of ["localStorage", "sessionStorage"] as const) {
    Object.defineProperty(globalThis, key, {
      configurable: true,
      get: () => jsdomWindow[key],
    });
  }
}

afterEach(() => {
  cleanup();
});

// jsdom lacks IntersectionObserver (used by motion's whileInView); stub it.
if (typeof window !== "undefined" && typeof window.IntersectionObserver === "undefined") {
  class MockIntersectionObserver {
    observe() {}
    unobserve() {}
    disconnect() {}
    takeRecords() {
      return [];
    }
    root = null;
    rootMargin = "";
    thresholds = [];
  }
  Object.defineProperty(window, "IntersectionObserver", {
    writable: true,
    value: MockIntersectionObserver,
  });
}

// jsdom lacks matchMedia; provide a deterministic light-system stub for all
// tests (individual tests may override it).
if (typeof window !== "undefined" && typeof window.matchMedia !== "function") {
  Object.defineProperty(window, "matchMedia", {
    writable: true,
    value: (query: string) => ({
      matches: false,
      media: query,
      addEventListener: () => {},
      removeEventListener: () => {},
      addListener: () => {},
      removeListener: () => {},
      onchange: null,
      dispatchEvent: () => false,
    }),
  });
}
