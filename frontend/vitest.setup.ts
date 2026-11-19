// Testing Library cleanup between tests (Vitest does not do this globally).
import { cleanup } from "@testing-library/react";
import "@testing-library/jest-dom/vitest";
import { afterEach } from "vitest";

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
