import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test.skip(
  process.env.EXPECT_SERVICES_READY !== "1",
  "Requires the migrated student database.",
);

test("filter approved problems, read a guide and save self-reported practice", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/#dsa");
  await expect(
    page.getByRole("heading", { name: "Sign in to continue" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Open account settings" }).click();
  await page.getByRole("button", { name: "Create a student account" }).click();
  await page
    .getByLabel("Email")
    .fill("dsa-" + crypto.randomUUID() + "@example.test");
  await page
    .getByLabel("Password", { exact: true })
    .fill("dsa browser testing password");
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByRole("link", { name: "Open verified DSA practice" }).click();
  await expect(page.getByText("12 of 12 problems shown.")).toBeVisible();
  await page.getByLabel("Topic and pattern").selectOption("hashing");
  await expect(
    page.getByRole("heading", { name: "Hash lookup" }),
  ).toBeVisible();
  const link = page.getByRole("link", { name: "Two Sum on LeetCode" });
  await expect(link).toHaveAttribute(
    "href",
    "https://leetcode.com/problems/two-sum/",
  );
  await expect(link).toHaveAttribute("rel", "noopener noreferrer");
  await page.getByLabel("Difficulty").selectOption("medium");
  await expect(
    page.getByText("No problems match these filters."),
  ).toBeVisible();
  await page.getByLabel("Difficulty").selectOption("easy");
  await page.getByLabel("Two Sum progress").selectOption("self_reported");
  await expect(page.getByText("Two Sum progress saved.")).toBeVisible();
  await page.getByLabel("Hide self-reported completions").check();
  await expect(
    page.getByText("No problems match these filters."),
  ).toBeVisible();

  await page.reload();
  await expect(page.getByLabel("Two Sum progress")).toHaveValue(
    "self_reported",
  );
  await page.getByLabel("Search titles").fill("two sum");
  await expect(page.getByText("1 of 12 problems shown.")).toBeVisible();
  const audit = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(audit.violations).toEqual([]);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  const exported = await page.request.get("/api/v1/auth/export");
  const data = await exported.json();
  expect(data.external_dsa_progress).toHaveLength(1);
  expect(data.submissions).toEqual([]);
  await page.getByRole("link", { name: "Account", exact: true }).click();
  await page.getByRole("button", { name: "Reset learning data" }).click();
  await expect(page.getByText("Learning data reset.")).toBeVisible();
  await page.getByRole("link", { name: "Open verified DSA practice" }).click();
  await expect(page.getByLabel("Two Sum progress")).toHaveValue("not_started");
  await page.getByRole("link", { name: "Account", exact: true }).click();
  await page
    .getByLabel("Type DELETE to permanently remove this account")
    .fill("DELETE");
  await page.getByRole("button", { name: "Delete account" }).click();
  await expect(page.getByText("Account deleted.")).toBeVisible();
});
