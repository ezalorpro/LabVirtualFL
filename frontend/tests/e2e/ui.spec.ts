import { expect, test } from "@playwright/test";

function delay(milliseconds: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

test("navegación por secciones, resumen, enlaces profundos y teclado", async ({
  page,
  request,
}) => {
  const projectName = `Navegación E2E ${Date.now()}`;
  const response = await request.post("/api/v1/projects", { data: { name: projectName } });
  expect(response.ok()).toBeTruthy();

  await page.goto("/");
  await expect(page.locator("#project-select option", { hasText: projectName })).toHaveCount(1);
  await page.selectOption("#project-select", { label: projectName });

  const overviewNav = page.getByRole("button", { name: "Resumen", exact: true });
  await expect(overviewNav).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("heading", { name: projectName, exact: true })).toBeVisible();

  await page.getByRole("button", { name: "Abrir Plantas" }).click();
  await expect(page).toHaveURL(/#plantas$/);
  const plantsNav = page.getByRole("button", { name: "Plantas", exact: true });
  await expect(plantsNav).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("heading", { name: "Plantas" })).toBeVisible();
  await expect(
    page.locator("#panel-plantas").getByText("Aún no hay plantas en este proyecto"),
  ).toBeVisible();

  const comparisonNav = page.getByRole("button", { name: "Comparación", exact: true });
  await comparisonNav.focus();
  await page.keyboard.press("Tab");
  await page.keyboard.press("Shift+Tab");
  await expect(comparisonNav).toBeFocused();
  const focusStyle = await comparisonNav.evaluate((element) => {
    const computed = getComputedStyle(element);
    return {
      outlineStyle: computed.outlineStyle,
      outlineWidth: computed.outlineWidth,
    };
  });
  expect(focusStyle.outlineStyle).not.toBe("none");
  expect(focusStyle.outlineWidth).not.toBe("0px");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/#comparacion$/);
  await expect(
    page.getByRole("heading", { name: "Comparación de ejecuciones" }),
  ).toBeVisible();

  await page.goto("/#sistemas");
  await expect(page.locator("#project-select option", { hasText: projectName })).toHaveCount(1);
  await page.selectOption("#project-select", { label: projectName });
  await expect(
    page.getByRole("button", { name: "Sistemas difusos", exact: true }),
  ).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("heading", { name: "Sistemas difusos" })).toBeVisible();

  await page.goto("/");
  await page.keyboard.press("Tab");
  const skipLink = page.getByRole("link", { name: "Saltar al contenido principal" });
  await expect(skipLink).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("#contenido-principal")).toBeFocused();
});

test("respeta prefers-reduced-motion", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  const navButton = page.getByRole("button", { name: "Resumen", exact: true });
  const styles = await navButton.evaluate((element) => {
    const computed = getComputedStyle(element);
    return {
      transitionDuration: computed.transitionDuration,
      animationName: computed.animationName,
    };
  });
  expect(styles.transitionDuration).toBe("0s");
  expect(styles.animationName).toBe("none");
});

test("muestra estados de carga de proyectos y de datos del proyecto", async ({ page }) => {
  const projectName = `Carga E2E ${Date.now()}`;
  await page.route("**/api/v1/projects", async (route) => {
    if (route.request().method() === "GET") {
      await delay(700);
    }
    await route.continue();
  });
  await page.route("**/api/v1/projects/*/plants", async (route) => {
    if (route.request().method() === "GET") {
      await delay(700);
    }
    await route.continue();
  });

  await page.goto("/");
  const projectsLoading = page
    .getByRole("status")
    .filter({ hasText: "Cargando proyectos…" });
  await expect(projectsLoading).toBeVisible();
  await expect(projectsLoading).toHaveCount(0, { timeout: 10_000 });

  await page.fill("#project-name", projectName);
  await page.getByRole("button", { name: "Crear proyecto", exact: true }).click();

  const dataLoading = page
    .getByRole("status")
    .filter({ hasText: "Cargando datos del proyecto…" });
  await expect(dataLoading).toBeVisible({ timeout: 10_000 });
  await page.getByRole("button", { name: "Plantas", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Plantas" })).toBeVisible();
  await expect(
    page.locator("#panel-plantas").getByText("Aún no hay plantas en este proyecto"),
  ).toBeVisible();
  await expect(dataLoading).toHaveCount(0, { timeout: 10_000 });
});
