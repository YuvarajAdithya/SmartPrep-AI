import { expect, test } from "@playwright/test";
import { randomUUID } from "node:crypto";

test("student can enable learning insights", async ({ page }) => {
  const initial = {
    csrf_token: "test-token", personalized_analysis: false, teaching_style: "guided",
    styles: ["concise", "guided", "detailed"], skills: [], patterns: [],
    hints: { requests: 0, levels: {}, exercises: [] }, recommendations: [], recent: [],
  };
  await page.route("**/api/v1/learning", (route) => route.fulfill({ json: initial }));
  await page.route("**/api/v1/learning/preferences", async (route) => {
    expect(route.request().postDataJSON()).toEqual({ personalized_analysis: true });
    await route.fulfill({ json: {
      ...initial, personalized_analysis: true,
      skills: [{ id: "values", label: "Values", score: 50, evidence_count: 2 }],
      recommendations: [{ title: "Review values", reason: "Review your quiz.", href: "#fundamentals" }],
    } });
  });
  await page.goto("/#insights");
  await expect(page.getByRole("heading", { name: "Learning insights" })).toBeVisible();
  await page.getByRole("button", { name: "Enable personalized analysis" }).click();
  await expect(page.getByText("Values · 50% · 2 observations")).toBeVisible();
  await expect(page.getByRole("link", { name: "Review values" })).toHaveAttribute("href", "#fundamentals");
});

test("real student evidence appears after opting in", async ({ page, baseURL }) => {
  test.skip(process.env.EXPECT_SERVICES_READY !== "1", "Requires the local database.");
  const origin = new URL(baseURL!).origin;
  const registration = await page.request.post("/api/v1/auth/register", {
    headers: { Origin: origin },
    data: { email: `insights-${randomUUID()}@example.test`, password: "local insights test password" },
  });
  expect(registration.status()).toBe(201);
  const initial = await (await page.request.get("/api/v1/learning")).json();
  const headers = { Origin: origin, "X-CSRF-Token": initial.csrf_token };
  try {
    const setup = await (await page.request.put("/api/v1/onboarding/setup", {
      headers, data: { language: "python", goal: "dsa", experience: "some" },
    })).json();
    const assessment = await page.request.post("/api/v1/onboarding/assessment", {
      headers, data: {
        assessment_id: setup.setup.assessment_id,
        answers: Object.fromEntries(setup.questions.map((question: { id: string }) => [question.id, 0])),
      },
    });
    expect(assessment.ok()).toBeTruthy();
    await page.goto("/#insights");
    await page.getByRole("button", { name: "Enable personalized analysis" }).click();
    await expect(page.getByRole("heading", { name: "Skill estimates" })).toBeVisible();
    await expect(page.getByRole("link", { name: /^Review / })).toHaveCount(3);
    await page.getByRole("button", { name: "Turn analysis off" }).click();
    await expect(page.getByText("Personalized analysis is off.")).toBeVisible();
  } finally {
    await page.request.delete("/api/v1/auth/profile", { headers, data: { confirm: "DELETE" } });
  }
});
