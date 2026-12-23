import { expect, test } from "@playwright/test";
import { randomUUID } from "node:crypto";

test("student generates and opens a practice exercise", async ({ page, baseURL }) => {
  test.skip(process.env.EXPECT_SERVICES_READY !== "1", "Requires the local database.");
  test.setTimeout(120000);
  const origin = new URL(baseURL!).origin;
  const registration = await page.request.post("/api/v1/auth/register", {
    headers: { Origin: origin },
    data: { email: `practice-${randomUUID()}@example.test`, password: "local practice test password" },
  });
  expect(registration.status()).toBe(201);
  const initial = await (await page.request.get("/api/v1/practice")).json();
  const headers = { Origin: origin, "X-CSRF-Token": initial.csrf_token };
  try {
    await page.goto("/#practice");
    await page.getByLabel("Practice focus").selectOption("sequences");
    const [generation] = await Promise.all([
      page.waitForResponse(
        (response) => response.url().endsWith("/api/v1/practice") && response.request().method() === "POST",
        { timeout: 95000 },
      ),
      page.getByRole("button", { name: "Generate practice" }).click(),
    ]);
    expect(generation.status(), await generation.text()).toBe(201);
    await expect(page.getByText(/AI-generated and validated|Verified original fallback/))
      .toBeVisible({ timeout: 20000 });
    await page.getByRole("button", { name: "Use plain text editor" }).click();
    await expect(page.getByRole("textbox", { name: "Code editor" })).toHaveValue(/def first_repeat/);
    await expect(page.getByRole("button", { name: "Submit for judging" })).toBeVisible();
  } finally {
    await page.request.delete("/api/v1/auth/profile", { headers, data: { confirm: "DELETE" } });
  }
});
