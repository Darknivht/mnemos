/**
 * Test helper: render with the providers components expect.
 * AuthProvider reads frontend config; with no VITE_ values it resolves to
 * the honest "unconfigured" state — no network, no credentials.
 */
import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { MemoryRouter } from "react-router-dom";

import { AuthProvider } from "../app/AuthProvider";
import { ThemeProvider } from "../app/ThemeProvider";

export function renderWithProviders(ui: ReactElement, { route = "/" } = {}) {
  return render(
    <ThemeProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter>
      </AuthProvider>
    </ThemeProvider>,
  );
}
