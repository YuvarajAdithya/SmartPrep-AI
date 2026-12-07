import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const accessibilityTags = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"];

test.skip(
  process.env.EXPECT_SERVICES_READY !== "1",
  "Requires a migrated database and Redis.",
);

test("register, change profile, sign in again, export and delete", async ({
  page,
}) => {
  const address = "review-" + crypto.randomUUID() + "@example.test";
  const password = "local browser account testing";
  await page.goto("/#account");
  await expect(
    page.getByRole("button", { name: "Sign in", exact: true }),
  ).toBeEnabled();
  const signInAudit = await new AxeBuilder({ page })
    .withTags(accessibilityTags)
    .analyze();
  expect(signInAudit.violations).toEqual([]);
  await page.getByRole("button", { name: "Create a student account" }).click();
  await page.getByLabel("Email").fill(address);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(
    page.getByRole("heading", { name: "Your profile" }),
  ).toBeVisible();
  const profileAudit = await new AxeBuilder({ page })
    .withTags(accessibilityTags)
    .analyze();
  expect(profileAudit.violations).toEqual([]);
  await page.getByLabel("Display name").fill("Review Learner");
  await page.getByLabel("Allow learning personalization").check();
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByText("Profile saved.")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Display name")).toHaveValue("Review Learner");
  await page.getByRole("link", { name: "Admin", exact: true }).click();
  await expect(
    page.getByText("Your account has student access."),
  ).toBeVisible();
  await page.getByRole("link", { name: "Open account settings" }).click();
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await page.getByLabel("Email").fill(address);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Your profile" }),
  ).toBeVisible();
  const exportResponse = await page.request.get("/api/v1/auth/export");
  expect(exportResponse.ok()).toBeTruthy();
  expect((await exportResponse.json()).user.email).toBe(address);
  await page
    .getByLabel("Type DELETE to permanently remove this account")
    .fill("DELETE");
  await page.getByRole("button", { name: "Delete account" }).click();
  await expect(page.getByText("Account deleted.")).toBeVisible();
});
