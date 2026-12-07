import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test.skip(
  process.env.EXPECT_SERVICES_READY !== "1",
  "Requires the migrated local database.",
);

test("student setup, saved baseline, recommendation and privacy reset", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/#onboarding");
  await expect(
    page.getByRole("heading", { name: "Sign in to continue" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Open account settings" }).click();
  await page.getByRole("button", { name: "Create a student account" }).click();
  await page
    .getByLabel("Email")
    .fill("baseline-" + crypto.randomUUID() + "@example.test");
  await page
    .getByLabel("Password", { exact: true })
    .fill("local baseline review password");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(
    page.getByRole("heading", { name: "Your profile" }),
  ).toBeVisible();
  await page.getByLabel("Allow learning personalization").check();
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByText("Profile saved.")).toBeVisible();
  await page.getByRole("link", { name: "Student", exact: true }).click();
  await page.getByRole("link", { name: "Start learning setup" }).click();
  await page.getByLabel("Programming language").selectOption("cpp");
  await page.getByLabel("Learning goal").selectOption("dsa");
  await page.getByLabel("Coding experience").selectOption("new");
  await page.getByRole("button", { name: "Save learning setup" }).click();
  await expect(
    page.getByRole("heading", { name: "Baseline assessment" }),
  ).toBeVisible();
  await page.reload();
  const questions = page
    .getByRole("group")
    .filter({ has: page.getByRole("radio") });
  await expect(questions).toHaveCount(6);
  await expect(questions.first()).toContainText("std::cout");
  for (const [index, choice] of [2, 0, 3, 1, 1, 0].entries()) {
    await questions.nth(index).getByRole("radio").nth(choice).check();
  }
  await page.getByRole("button", { name: "Submit assessment" }).click();
  await expect(page.getByText("5 of 6 correct")).toBeVisible();
  await expect(
    page.getByText("Practice indexing a short sequence"),
  ).toBeVisible();
  await page.reload();
  await expect(page.getByText("5 of 6 correct")).toBeVisible();
  const rules = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"];
  const audit = await new AxeBuilder({ page }).withTags(rules).analyze();
  expect(audit.violations).toEqual([]);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  const exported = await page.request.get("/api/v1/auth/export");
  expect((await exported.json()).baseline_assessment.result.correct).toBe(5);
  await page.getByRole("link", { name: "Account", exact: true }).click();
  await page.getByRole("button", { name: "Reset learning data" }).click();
  await expect(page.getByText("Learning data reset.")).toBeVisible();
  await page.goto("/#onboarding");
  await expect(
    page.getByRole("heading", { name: "Choose your starting point" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Account", exact: true }).click();
  await page
    .getByLabel("Type DELETE to permanently remove this account")
    .fill("DELETE");
  await page.getByRole("button", { name: "Delete account" }).click();
  await expect(page.getByText("Account deleted.")).toBeVisible();
});
