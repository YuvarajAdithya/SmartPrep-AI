import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import App from "./App";

afterEach(() => vi.unstubAllGlobals());
it("shows all agreed stages and honest unavailable service status", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
  render(<App />);
  expect(screen.getAllByRole("listitem")).toHaveLength(15);
  await waitFor(() => expect(screen.getByText("offline")).toBeInTheDocument());
  expect(
    screen.getByRole("link", { name: "Open your account" }),
  ).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Check services again" }));
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(4));
});
