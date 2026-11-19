// Testing Library cleanup between tests (Vitest does not do this globally).
import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

afterEach(() => {
  cleanup();
});
