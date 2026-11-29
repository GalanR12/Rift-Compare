import { expect, test } from "@playwright/test";

import { comparisonFixture } from "../src/test/fixtures";

test("runs a deterministic two-player comparison", async ({ page }) => {
  await page.route("**/api/comparisons/", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(comparisonFixture()),
    });
  });

  await page.goto("/");
  await page.getByLabel("Game name").nth(0).fill("ExampleOne");
  await page.getByLabel("Tag line").nth(0).fill("EUW");
  await page.getByLabel("Game name").nth(1).fill("ExampleTwo");
  await page.getByLabel("Tag line").nth(1).fill("EUW");
  await page.getByRole("button", { name: /compare players/i }).click();

  await expect(page.getByRole("heading", { name: "Performance profiles" })).toBeVisible();
  await expect(page.getByRole("tab", { name: "ADC vs ADC" })).toBeVisible();
  await expect(page.getByText("Low sample warning")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Shared matches" })).toBeVisible();
  await expect(page.getByText("Kai'Sa").first()).toBeVisible();
});
