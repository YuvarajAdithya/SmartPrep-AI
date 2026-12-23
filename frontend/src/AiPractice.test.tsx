import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import AiPractice from "./AiPractice";

const exercise = {
  id: "practice-id", title: "Rising tide readings", family: "warming-steps",
  origin: "fallback", statement: "Count adjacent increases.",
  constraints: "At most 32 integers.", selection_reason: "General practice.",
  fallback_reason: "model_unavailable",
  examples: [{ values: [1, 2], expected: 1 }],
  starter: "def count_warming_steps(readings):\n    return 0\n", attempts: [],
};

afterEach(() => vi.unstubAllGlobals());

test("creates a validated fallback and explains the offline judge", async () => {
  const fetch = vi.fn(async (url: string, options?: RequestInit) => ({
    ok: true,
    json: async () => {
      if (options?.method === "POST") return { exercise };
      if (url.includes("?language=")) return { exercise };
      return { csrf_token: "token", judge_available: false, languages: [["python", "Python"]], exercises: [] };
    },
  }));
  vi.stubGlobal("fetch", fetch);
  render(<AiPractice />);
  const generate = await screen.findByRole("button", { name: "Generate practice" });
  fireEvent.click(generate);
  await screen.findByText("Verified original fallback");
  expect(JSON.parse(fetch.mock.calls.find(([, options]) => options?.method === "POST")![1]!.body as string))
    .toEqual({ focus: "auto" });
  fireEvent.click(screen.getByRole("button", { name: "Use plain text editor" }));
  expect(screen.getByRole("textbox", { name: "Code editor" })).toHaveValue(exercise.starter);
  expect(screen.getByRole("button", { name: "Submit for judging" })).toBeDisabled();
});
