import { expect, test } from "@playwright/test";

test.skip(
  process.env.EXPECT_SERVICES_READY !== "1",
  "Requires migrated MySQL and Redis.",
);

test("Monaco starts and drafts save, recover, and resolve version conflicts", async ({
  page,
}) => {
  test.setTimeout(60000);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/#workspace");
  await expect(
    page.getByRole("heading", { name: "A student account is required" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Open account settings" }).click();
  await page.getByRole("button", { name: "Create a student account" }).click();
  await page
    .getByLabel("Email")
    .fill("editor-" + crypto.randomUUID() + "@example.test");
  await page
    .getByLabel("Password", { exact: true })
    .fill("workspace browser test password");
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByRole("link", { name: "Open coding workspace" }).click();
  await expect(page.locator(".monaco-editor")).toBeVisible();
  await expect(page.locator(".view-lines")).toContainText(
    "count_warming_steps",
  );
  await expect(
    page.getByRole("button", { name: "Indent selection", exact: true }),
  ).toBeVisible();
  await page
    .getByRole("combobox", { name: "Case", exact: true })
    .selectOption("1");
  await expect(page.getByText("There are no adjacent readings.")).toBeVisible();

  const path = "/api/v1/workspace/warming-steps/python";
  await page.locator(".view-lines").click();
  await page.keyboard.press("Control+a");
  await page.keyboard.insertText("# autosaved text");
  await expect(page.getByText("Draft saved", { exact: false })).toBeVisible();
  expect((await (await page.request.get(path)).json()).code).toBe(
    "# autosaved text",
  );
  await page
    .getByRole("button", { name: "Indent selection", exact: true })
    .click();
  await expect
    .poll(async () => (await (await page.request.get(path)).json()).code)
    .toBe("    # autosaved text");
  await page
    .getByRole("button", { name: "Outdent selection", exact: true })
    .click();
  await expect
    .poll(async () => (await (await page.request.get(path)).json()).code)
    .toBe("# autosaved text");
  await page.getByLabel("Code language").selectOption("java");
  await expect(page.locator(".view-lines")).toContainText("class");
  await expect(page.locator(".view-lines")).toContainText("countWarmingSteps");
  await page.getByLabel("Code language").selectOption("python");
  await expect(page.locator(".view-lines")).toContainText("# autosaved text");

  await page.route("**" + path, (route) =>
    route.request().method() === "PUT" ? route.abort() : route.continue(),
  );
  await page.getByRole("button", { name: "Use plain text editor" }).click();
  await page
    .getByRole("textbox", { name: "Code editor" })
    .fill("# recovered text");
  await expect(
    page.getByText("Could not save.", { exact: false }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByText("Recovered text from this browser tab."),
  ).toBeVisible();
  await page.unroute("**" + path);
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByText("Draft saved", { exact: false })).toBeVisible();
  expect((await (await page.request.get(path)).json()).code).toBe(
    "# recovered text",
  );

  const overview = await (await page.request.get("/api/v1/workspace")).json();
  const current = await (await page.request.get(path)).json();
  const otherTab = await page.request.put(path, {
    headers: {
      Origin: new URL(page.url()).origin,
      "X-CSRF-Token": overview.csrf_token,
    },
    data: { code: "# newer text", revision: current.revision },
  });
  expect(otherTab.ok()).toBeTruthy();
  await page.getByRole("button", { name: "Use plain text editor" }).click();
  await page
    .getByRole("textbox", { name: "Code editor" })
    .fill("# older tab text");
  await expect(
    page.getByText("A newer draft was saved elsewhere.", { exact: false }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Use saved version" }).click();
  await expect(page.getByRole("textbox", { name: "Code editor" })).toHaveValue(
    "# newer text",
  );
  await page.getByRole("link", { name: "Account", exact: true }).click();
  await page
    .getByLabel("Type DELETE to permanently remove this account")
    .fill("DELETE");
  await page.getByRole("button", { name: "Delete account" }).click();
  await expect(page.getByText("Account deleted.")).toBeVisible();
  expect(errors).toEqual([]);
});
