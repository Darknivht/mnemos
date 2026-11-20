/**
 * Test helpers: render with the providers components expect.
 * AuthProvider reads frontend config; with no VITE_ values it resolves to
 * the honest "unconfigured" state — no network, no credentials.
 */
import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { createMemoryRouter, MemoryRouter, RouterProvider } from "react-router-dom";

import { AuthProvider } from "../app/AuthProvider";
import { ThemeProvider } from "../app/ThemeProvider";
import { ToastProvider } from "../components/ui/Toast";

export function renderWithProviders(ui: ReactElement, { route = "/" } = {}) {
  return render(
    <ThemeProvider>
      <AuthProvider>
        <ToastProvider>
          <MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter>
        </ToastProvider>
      </AuthProvider>
    </ThemeProvider>,
  );
}

/** Render a full route tree (for shells/pages needing data-router context). */
export function renderRoutes(routes: Parameters<typeof createMemoryRouter>[0], initial = "/") {
  const router = createMemoryRouter(routes, { initialEntries: [initial] });
  return render(
    <ThemeProvider>
      <AuthProvider>
        <ToastProvider>
          <RouterProvider router={router} />
        </ToastProvider>
      </AuthProvider>
    </ThemeProvider>,
  );
}
