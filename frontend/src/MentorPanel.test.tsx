import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import MentorPanel from "./MentorPanel";

const props = {
  exercise: "warming-steps",
  language: "python",
  code: "def count(a):\n    return len(a)\n",
  csrf: "test-token",
  tooLong: false,
};

afterEach(() => vi.unstubAllGlobals());

test("requests a progressive hint using the current draft", async () => {
  const fetch = vi.fn().mockResolvedValue({
    ok: true,
    json: async () => ({ answer: "Track the previous reading." }),
  });
  vi.stubGlobal("fetch", fetch);
  render(<MentorPanel {...props} />);
  fireEvent.click(screen.getByRole("button", { name: "Hint 2" }));
  await screen.findByText("Track the previous reading.");
  const [url, options] = fetch.mock.calls[0];
  expect(url).toBe("/api/v1/mentor");
  expect(JSON.parse(options.body)).toMatchObject({
    exercise: props.exercise,
    language: props.language,
    source: props.code,
    mode: "hint",
    hint_level: 2,
  });
});

test("shows errors and permits another request", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
    ok: false,
    json: async () => ({ error: { message: "The local mentor is unavailable." } }),
  }));
  render(<MentorPanel {...props} />);
  fireEvent.click(screen.getByRole("button", { name: "Explain code" }));
  await screen.findByRole("alert");
  await waitFor(() => expect(screen.getByRole("button", { name: "Explain code" })).toBeEnabled());
});
