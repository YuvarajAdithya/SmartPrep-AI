import { expect, test } from "@playwright/test";

test.skip(process.env.EXPECT_JUDGE_READY !== "1", "Requires the offline judge VM.");

test("a student can run samples, submit for judging, and cancel", async ({ page }) => {
  test.setTimeout(120000);
  await page.goto("/#workspace");
  await page.getByRole("link", { name: "Open account settings" }).click();
  await page.getByRole("button", { name: "Create a student account" }).click();
  await page.getByLabel("Email").fill(`judge-${crypto.randomUUID()}@example.test`);
  await page.getByLabel("Password", { exact: true }).fill("judge browser test password");
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByRole("link", { name: "Open coding workspace" }).click();
  await expect(page.getByText("The isolated judge is ready.")).toBeVisible();
  await page.getByRole("button", { name: "Use plain text editor" }).click();
  const editor = page.getByRole("textbox", { name: "Code editor" });
  await editor.fill(
    "def count_warming_steps(readings):\n" +
      "    return sum(a < b for a, b in zip(readings, readings[1:]))\n",
  );
  const history = page.getByRole("list", { name: "Submissions for this exercise" });
  await page.getByRole("button", { name: "Run sample cases" }).click();
  await expect(history.getByText("Samples passed", { exact: true })).toBeVisible({ timeout: 30000 });
  await page.getByRole("button", { name: "Submit for judging" }).click();
  await expect(history.getByText("Accepted", { exact: true })).toBeVisible({ timeout: 45000 });
  await editor.fill("def count_warming_steps(readings):\n    while True:\n        pass\n");
  await page.getByRole("button", { name: "Submit for judging" }).click();
  await history.getByRole("button", { name: "Cancel submission" }).click();
  await expect(history.getByText("Cancelled", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Account", exact: true }).click();
  await page.getByLabel("Type DELETE to permanently remove this account").fill("DELETE");
  await page.getByRole("button", { name: "Delete account" }).click();
  await expect(page.getByText("Account deleted.")).toBeVisible();
});
