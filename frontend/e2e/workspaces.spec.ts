import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("admin navigation, themes, keyboard skip and unknown links", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Admin", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Operations overview" }),
  ).toBeVisible();
  await page.getByLabel("Theme").selectOption("dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("link", { name: "Skip to content" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("main")).toBeFocused();
  await expect(page).toHaveURL(/#admin$/);
  await page.getByRole("link", { name: "View the project roadmap" }).click();
  await expect(page.getByRole("listitem")).toHaveCount(15);
  await page.goBack();
  await expect(
    page.getByRole("heading", { name: "Operations overview" }),
  ).toBeVisible();
  await page.goto("/#unavailable");
  await page.getByRole("link", { name: "Return to learning desk" }).click();
  await expect(
    page.getByRole("heading", { name: "Learning desk" }),
  ).toBeVisible();
});

test("offline service status recovers on retry", async ({ page }) => {
  await page.route("**/api/v1/health/*", (route) => route.abort());
  await page.goto("/#admin");
  await expect(page.getByText("offline", { exact: true })).toBeVisible();
  await page.unroute("**/api/v1/health/*");
  await page.getByRole("button", { name: "Check services again" }).click();
  await expect(page.getByText("online", { exact: true })).toBeVisible();
});

for (const view of ["student", "admin"]) {
  for (const theme of ["light", "dark"]) {
    test(`${view} / ${theme} passes automated accessibility checks`, async ({
      page,
    }) => {
      await page.setViewportSize({ width: 360, height: 800 });
      await page.goto("/#" + view);
      await page.getByLabel("Theme").selectOption(theme);
      await expect(page.getByText("online", { exact: true })).toBeVisible();
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= window.innerWidth,
        ),
      ).toBe(true);
      const results = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
        .analyze();
      expect(results.violations).toEqual([]);
    });
  }
}
