import { expect, test } from "@playwright/test";

test("mentor uses the current workspace draft and displays a response", async ({ page }) => {
  await page.route("**/api/v1/workspace", (route) => route.fulfill({ json: {
    owner: "browser-test",
    csrf_token: "test-token",
    preferred_language: "python",
    languages: [["python", "Python"]],
    exercises: [{ id: "warming-steps", title: "Count warming steps" }],
    max_code_bytes: 8192,
  } }));
  await page.route("**/api/v1/workspace/warming-steps/python", (route) => route.fulfill({ json: {
    title: "Count warming steps", prompt: "Count increases.", constraints: "Integer readings.",
    starter: "def count(a):\n    return 0\n", code: "def count(a):\n    return 0\n", revision: 0,
    samples: [{ input: "[1, 2]", output: "1", explanation: "One increase." }],
  } }));
  await page.route("**/api/v1/judge", (route) => route.fulfill({ json: { available: false, submissions: [] } }));
  await page.route("**/api/v1/mentor", async (route) => {
    expect(route.request().postDataJSON()).toMatchObject({
      exercise: "warming-steps", language: "python", mode: "hint", hint_level: 2,
      source: "def count(a):\n    return 7\n",
    });
    await route.fulfill({ json: { answer: "Compare adjacent readings." } });
  });
  await page.goto("/#workspace");
  await page.getByRole("button", { name: "Use plain text editor" }).click();
  await page.getByRole("textbox", { name: "Code editor" }).fill("def count(a):\n    return 7\n");
  await page.getByRole("button", { name: "Hint 2" }).click();
  await expect(page.getByText("Compare adjacent readings.")).toBeVisible();
});
