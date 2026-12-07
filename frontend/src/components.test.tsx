import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ErrorBoundary } from "./components";

it("offers recovery when a workspace fails to render", () => {
  function BrokenView(): never {
    throw new Error("unavailable");
  }
  const report = vi.spyOn(console, "error").mockImplementation(() => {});
  try {
    render(
      <ErrorBoundary>
        <BrokenView />
      </ErrorBoundary>,
    );
    expect(
      screen.getByRole("heading", { name: "Workspace could not open" }),
    ).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Reload workspace" }),
    ).toBeVisible();
  } finally {
    report.mockRestore();
  }
});
