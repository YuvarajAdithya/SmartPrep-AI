import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import LearningIntelligence from "./LearningIntelligence";

const initial = {
  csrf_token: "test-token",
  personalized_analysis: false,
  teaching_style: "guided",
  styles: ["concise", "guided", "detailed"],
  skills: [],
  patterns: [],
  hints: { requests: 0, levels: {}, exercises: [] },
  recommendations: [],
  recent: [],
};

afterEach(() => vi.unstubAllGlobals());

test("enables insights and saves a teaching preference", async () => {
  const fetch = vi.fn()
    .mockResolvedValueOnce({ ok: true, json: async () => initial })
    .mockResolvedValueOnce({ ok: true, json: async () => ({
      ...initial, personalized_analysis: true,
      skills: [{ id: "values", label: "Values", score: 50, evidence_count: 2 }],
      recommendations: [{ title: "Review values", reason: "Review your quiz.", href: "#fundamentals" }],
    }) })
    .mockResolvedValueOnce({ ok: true, json: async () => ({
      ...initial, personalized_analysis: true, teaching_style: "detailed",
    }) });
  vi.stubGlobal("fetch", fetch);
  render(<LearningIntelligence />);
  await screen.findByText("Personalized analysis is off.");
  fireEvent.click(screen.getByRole("button", { name: "Enable personalized analysis" }));
  await screen.findByText("Values · 50% · 2 observations");
  expect(JSON.parse(fetch.mock.calls[1][1].body)).toEqual({ personalized_analysis: true });
  fireEvent.change(screen.getByLabelText("Teaching style"), { target: { value: "detailed" } });
  fireEvent.click(screen.getByRole("button", { name: "Save style" }));
  await screen.findByText("Learning preferences saved.");
  await waitFor(() => expect(JSON.parse(fetch.mock.calls[2][1].body)).toEqual({ teaching_style: "detailed" }));
});

test("shows a retry when the profile is unavailable", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("Offline")));
  render(<LearningIntelligence />);
  await screen.findByRole("alert");
  expect(screen.getByRole("button", { name: "Retry" })).toBeEnabled();
});
