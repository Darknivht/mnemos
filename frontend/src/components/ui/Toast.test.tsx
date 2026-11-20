/**
 * Toast tests (Stage 4): notifications render and are dismissible.
 */
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { ToastProvider } from "./Toast";
import { useToast } from "./toastContext";

function Trigger() {
  const { notify } = useToast();
  return (
    <button type="button" onClick={() => notify("success", "Upload complete")}>
      trigger
    </button>
  );
}

describe("Toast", () => {
  it("shows a notification and allows dismissal", async () => {
    const user = userEvent.setup();
    render(
      <ToastProvider>
        <Trigger />
      </ToastProvider>,
    );
    await user.click(screen.getByRole("button", { name: "trigger" }));
    expect(screen.getByText("Upload complete")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Dismiss notification" }));
    expect(screen.queryByText("Upload complete")).not.toBeInTheDocument();
  });
});
