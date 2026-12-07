import { expect, test } from "@playwright/test";

test("desktop shell reaches the real API and navigates the roadmap", async ({
  page,
}, testInfo) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(page.getByText("online", { exact: true })).toBeVisible();
  if (process.env.EXPECT_SERVICES_READY === "1") {
    await expect(page.getByText("ready", { exact: true })).toHaveCount(2);
  }
  await page.screenshot({
    path: testInfo.outputPath("desktop.png"),
    fullPage: true,
  });
  await page.getByRole("link", { name: "Explore the 15-stage plan" }).click();
  await expect(page).toHaveURL(/#roadmap$/);
  await expect(page.getByRole("listitem")).toHaveCount(15);
  expect(errors).toEqual([]);
});

test("mobile shell fits and exposes keyboard navigation", async ({
  page,
}, testInfo) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("link", { name: "Skip to content" }),
  ).toBeFocused();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  await expect(page.getByText("online", { exact: true })).toBeVisible();
  await page.screenshot({
    path: testInfo.outputPath("mobile.png"),
    fullPage: true,
  });
});
