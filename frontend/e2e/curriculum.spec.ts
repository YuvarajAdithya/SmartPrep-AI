import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test.skip(
  process.env.EXPECT_SERVICES_READY !== "1",
  "Requires migrated MySQL and Redis.",
);

test("practice, quiz retries, prerequisite unlock and saved track progress", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/#fundamentals");
  await expect(
    page.getByRole("heading", { name: "Sign in to continue" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Open account settings" }).click();
  await page.getByRole("button", { name: "Create a student account" }).click();
  await page
    .getByLabel("Email")
    .fill("course-" + crypto.randomUUID() + "@example.test");
  await page
    .getByLabel("Password", { exact: true })
    .fill("local course test password");
  await page.getByRole("button", { name: "Create account" }).click();
  await page
    .getByRole("link", { name: "Open programming fundamentals" })
    .click();

  const values = page.getByRole("button", {
    name: "Values, variables and output",
  });
  const conditions = page.getByRole("button", {
    name: "Conditions and branches",
  });
  await expect(conditions).toBeDisabled();
  await values.click();
  await expect(
    page.getByRole("heading", { name: "Practice exercise" }),
  ).toBeVisible();
  await page.getByText("Show a hint").click();
  await expect(
    page.getByText("A square has four sides of equal length."),
  ).toBeVisible();
  await page.getByText("Compare with a worked solution").click();
  await expect(
    page.getByText("print(4 * side)", { exact: false }),
  ).toBeVisible();
  const quiz = page.getByRole("group").filter({ has: page.getByRole("radio") });
  await quiz.nth(0).getByRole("radio", { name: "20", exact: true }).check();
  await quiz.nth(1).getByRole("radio", { name: "12", exact: true }).check();
  await page.getByRole("button", { name: "Check quiz answers" }).click();
  await expect(page.getByText("1 of 2 correct.")).toBeVisible();
  await expect(conditions).toBeDisabled();

  await quiz.nth(0).getByRole("radio", { name: "11", exact: true }).check();
  await page.getByRole("button", { name: "Check quiz answers" }).click();
  await expect(page.getByText("1 of 6 lessons complete")).toBeVisible();
  await expect(conditions).toBeEnabled();
  const result = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(result.violations).toEqual([]);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);

  await page.reload();
  await expect(page.getByText("1 of 6 lessons complete")).toBeVisible();
  await page.getByLabel("Language track").selectOption("java");
  await expect(page.getByText("0 of 6 lessons complete")).toBeVisible();
  await expect(conditions).toBeDisabled();
  await page.getByRole("link", { name: "Account", exact: true }).click();
  await page.getByRole("button", { name: "Reset learning data" }).click();
  await expect(page.getByText("Learning data reset.")).toBeVisible();
  await page
    .getByRole("link", { name: "Open programming fundamentals" })
    .click();
  await expect(page.getByText("0 of 6 lessons complete")).toBeVisible();
  await page.getByRole("link", { name: "Account", exact: true }).click();
  await page
    .getByLabel("Type DELETE to permanently remove this account")
    .fill("DELETE");
  await page.getByRole("button", { name: "Delete account" }).click();
  await expect(page.getByText("Account deleted.")).toBeVisible();
});
