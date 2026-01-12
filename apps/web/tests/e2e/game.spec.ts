import { test, expect } from "@playwright/test";

test.describe("Game Flow", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("should display the start screen", async ({ page }) => {
    await expect(page.getByRole("heading", { name: /Isle of Echoes/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /Begin Investigation/i })).toBeVisible();
  });

  test("should allow entering a custom seed", async ({ page }) => {
    const seedInput = page.getByLabel(/Seed/i);
    await expect(seedInput).toBeVisible();
    await seedInput.fill("12345");
    await expect(seedInput).toHaveValue("12345");
  });

  test("should start a new game run", async ({ page }) => {
    await page.getByRole("button", { name: /Begin Investigation/i }).click();
    
    await expect(page).toHaveURL(/\/run\/.+/);
    
    await expect(page.getByRole("heading", { name: /Isle of Echoes/i })).toBeVisible();
  });

  test("should display the game interface after starting", async ({ page }) => {
    await page.getByRole("button", { name: /Begin Investigation/i }).click();
    await expect(page).toHaveURL(/\/run\/.+/);

    await expect(page.getByPlaceholder(/What do you do/i)).toBeVisible();

    await expect(page.getByRole("button", { name: /Act/i })).toBeVisible();

    await expect(page.getByRole("button", { name: /State/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /Clues/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /Timeline/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /Logs/i })).toBeVisible();
  });
});

test.describe("Inspector Panel", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: /Begin Investigation/i }).click();
    await expect(page).toHaveURL(/\/run\/.+/);
  });

  test("should switch between inspector tabs", async ({ page }) => {
    await page.getByRole("button", { name: /State/i }).click();
    
    await page.getByRole("button", { name: /Clues/i }).click();
    await expect(page.getByText(/Discovered/i)).toBeVisible();

    await page.getByRole("button", { name: /Timeline/i }).click();

    await page.getByRole("button", { name: /Logs/i }).click();
  });

  test("should display state information", async ({ page }) => {
    await page.getByRole("button", { name: /State/i }).click();
    
    await expect(page.getByText(/Location/i)).toBeVisible();
    await expect(page.getByText(/Time/i)).toBeVisible();
    await expect(page.getByText(/Tension/i)).toBeVisible();
  });
});

test.describe("Turn Submission", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: /Begin Investigation/i }).click();
    await expect(page).toHaveURL(/\/run\/.+/);
  });

  test("should submit a player action", async ({ page }) => {
    const input = page.getByPlaceholder(/What do you do/i);
    await input.fill("I look around the beach");
    
    await page.getByRole("button", { name: /Act/i }).click();

    await expect(page.getByText(/I look around the beach/i)).toBeVisible();
  });

  test("should clear input after submission", async ({ page }) => {
    const input = page.getByPlaceholder(/What do you do/i);
    await input.fill("I search the wreck");
    await page.getByRole("button", { name: /Act/i }).click();

    await expect(input).toHaveValue("");
  });

  test("should update inspector after turn", async ({ page }) => {
    const input = page.getByPlaceholder(/What do you do/i);
    await input.fill("I wait and observe");
    await page.getByRole("button", { name: /Act/i }).click();

    await page.getByRole("button", { name: /Logs/i }).click();
    
    await expect(page.getByText(/Planner Output/i)).toBeVisible();
    await expect(page.getByText(/Engine Decision/i)).toBeVisible();
  });

  test("should submit on Enter key", async ({ page }) => {
    const input = page.getByPlaceholder(/What do you do/i);
    await input.fill("I examine the rocks");
    await input.press("Enter");

    await expect(page.getByText(/I examine the rocks/i)).toBeVisible();
  });

  test("should not submit empty input", async ({ page }) => {
    const submitButton = page.getByRole("button", { name: /Act/i });
    
    await expect(submitButton).toBeDisabled();
  });
});

test.describe("Navigation", () => {
  test("should navigate back to start from game", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("button", { name: /Begin Investigation/i }).click();
    await expect(page).toHaveURL(/\/run\/.+/);

    await page.getByText(/Exit/i).click();

    await expect(page).toHaveURL("/");
  });
});
