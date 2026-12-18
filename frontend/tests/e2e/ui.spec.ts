import { expect, test, type Page } from "@playwright/test";
import { gotoApp } from "./helpers";

function delay(milliseconds: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

async function openProjectByName(page: Page, name: string) {
  await gotoApp(page);
  await expect(page.locator("#project-select option", { hasText: name })).toHaveCount(1);
  await page.selectOption("#project-select", { label: name });
}

test("navegación por secciones, resumen, enlaces profundos y teclado", async ({
  page,
  request,
}) => {
  const projectName = `Navegación E2E ${Date.now()}`;
  const response = await request.post("/api/v1/projects", { data: { name: projectName } });
  expect(response.ok()).toBeTruthy();

  await gotoApp(page);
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

  await gotoApp(page, "/#sistemas");
  await expect(page.locator("#project-select option", { hasText: projectName })).toHaveCount(1);
  await page.selectOption("#project-select", { label: projectName });
  await expect(
    page.getByRole("button", { name: "Sistemas difusos", exact: true }),
  ).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("heading", { name: "Sistemas difusos" })).toBeVisible();

  await gotoApp(page);
  await page.keyboard.press("Tab");
  const skipLink = page.getByRole("link", { name: "Saltar al contenido principal" });
  await expect(skipLink).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("#contenido-principal")).toBeFocused();
});

test("respeta prefers-reduced-motion", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await gotoApp(page);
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

  await gotoApp(page);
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

test("permite editar una planta y muestra su vista visual", async ({ page, request }) => {
  const projectName = `Plantas visuales E2E ${Date.now()}`;
  const projectResponse = await request.post("/api/v1/projects", {
    data: { name: projectName },
  });
  expect(projectResponse.ok()).toBeTruthy();
  const projectId = ((await projectResponse.json()) as { id: string }).id;
  const plantResponse = await request.post(`/api/v1/projects/${projectId}/plants`, {
    data: {
      name: "Planta original",
      time_domain: "continuous",
      numerator: [1],
      denominator: [1, 2],
    },
  });
  expect(plantResponse.ok()).toBeTruthy();

  await openProjectByName(page, projectName);
  await page.getByRole("button", { name: "Plantas", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Plantas" })).toBeVisible();
  await expect(page.locator("#plants-title + ul")).toContainText("G(s) = 1 / (s + 2)");
  await expect(page.getByText("Diagrama de bloques · Planta original")).toBeVisible();
  await expect(
    page.getByRole("img", { name: /Respuesta al escalón · Planta original/ }),
  ).toBeVisible({ timeout: 15_000 });
  await expect(page.locator(".tf-view")).toContainText("s + 2");

  await page.getByRole("button", { name: "Editar Planta original" }).click();
  await expect(page.locator("#plant-form-title")).toContainText(
    "Editar planta · Planta original",
  );
  await page.fill("#plant-name", "Planta editada");
  await page.fill("#plant-description", "Planta ajustada en la UI");
  await page.fill("#plant-denominator", "1, 4");
  const previewResponse = page.waitForResponse(
    (response) =>
      response.url().includes("/analysis/step") &&
      response.request().method() === "POST" &&
      response.ok(),
  );
  await page.getByRole("button", { name: "Actualizar planta" }).click();
  await previewResponse;
  await expect(
    page.getByRole("status").filter({ hasText: "Planta actualizada: Planta editada." }),
  ).toBeVisible();
  await expect(page.locator("#plants-title + ul")).toContainText("Planta editada");
  await expect(page.locator("#plants-title + ul")).toContainText("s + 4");
  await expect(page.locator(".tf-view")).toContainText("s + 4");
  await expect(page.getByRole("button", { name: "Crear planta", exact: true })).toBeVisible();
  await expect(
    page.getByRole("img", { name: /Respuesta al escalón · Planta editada/ }),
  ).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText("Diagrama de bloques · Planta editada")).toBeVisible();
});

test("muestra curvas de membresía y diagramas de controlador y lazo", async ({
  page,
  request,
}) => {
  const projectName = `Visual E2E ${Date.now()}`;
  const projectResponse = await request.post("/api/v1/projects", {
    data: { name: projectName },
  });
  expect(projectResponse.ok()).toBeTruthy();

  await openProjectByName(page, projectName);
  await page.getByRole("button", { name: "Sistemas difusos", exact: true }).click();
  await expect(
    page.getByRole("img", { name: /Funciones de membresía · error/ }).first(),
  ).toBeVisible({ timeout: 15_000 });
  await expect(
    page.getByRole("img", { name: /Funciones de membresía · control/ }).first(),
  ).toBeVisible();

  await page.getByRole("button", { name: "Controladores", exact: true }).click();
  await expect(page.getByText("Composición actual · Controlador")).toBeVisible();
  await expect(page.getByRole("img", { name: /Diagrama del controlador/ })).toBeVisible();

  await page.getByRole("button", { name: "Simulaciones", exact: true }).click();
  await expect(page.getByText("Diagrama del lazo de control")).toBeVisible();
  await expect(page.getByRole("img", { name: /Diagrama del lazo de control/ })).toBeVisible();
});

test("crea un ejemplo avanzado con simulaciones y superficie 3D listas", async ({
  page,
}) => {
  await gotoApp(page);
  await page.getByRole("button", { name: "Ejemplos", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Catálogo de ejemplos" })).toBeVisible();
  const exampleCard = page
    .locator(".example-card")
    .filter({ hasText: "Mamdani PD avanzado con superficie 3D" });
  await expect(exampleCard).toContainText("4 simulación(es) lista(s)");
  await exampleCard.getByRole("button", { name: "Crear proyecto de ejemplo" }).click();
  await expect(
    page.getByRole("heading", {
      name: "Mamdani PD avanzado con superficie 3D",
      exact: true,
    }),
  ).toBeVisible({ timeout: 15_000 });

  await page.getByRole("button", { name: "Simulaciones", exact: true }).click();
  const historyRows = page
    .locator("table", { hasText: "Historial de simulaciones" })
    .locator("tbody tr");
  await expect(historyRows).toHaveCount(4);
  await expect(historyRows.filter({ hasText: "succeeded" })).toHaveCount(4, {
    timeout: 60_000,
  });

  await page.getByRole("button", { name: "Sistemas difusos", exact: true }).click();
  await page.selectOption("#surface-system", { label: "Mamdani PD error-derivada (mamdani)" });
  await page.getByRole("button", { name: "Calcular superficie" }).click();
  await expect(
    page.getByRole("img", { name: /Superficie 3D de control/ }),
  ).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText(/error × d_error/)).toBeVisible();
});

test("muestra un resultado activo por vez y lo enfoca al calcular", async ({
  page,
  request,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const projectName = `Resultados E2E ${Date.now()}`;
  const projectResponse = await request.post("/api/v1/projects", {
    data: { name: projectName },
  });
  expect(projectResponse.ok()).toBeTruthy();
  const projectId = ((await projectResponse.json()) as { id: string }).id;
  const plantResponse = await request.post(`/api/v1/projects/${projectId}/plants`, {
    data: {
      name: "Planta de resultados",
      time_domain: "continuous",
      numerator: [1],
      denominator: [1, 2],
    },
  });
  expect(plantResponse.ok()).toBeTruthy();

  await openProjectByName(page, projectName);
  await page.getByRole("button", { name: "Herramientas clásicas", exact: true }).click();
  await expect(page.locator("#classic-plant")).not.toHaveValue("");

  await page.getByRole("button", { name: "Respuesta en frecuencia", exact: true }).click();
  const frequencyResult = page.locator("#panel-clasicas .result-box.result-focus");
  await expect(
    page.getByRole("heading", { name: /Respuesta en frecuencia ·/ }),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: "Mostrar Respuesta en frecuencia" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await expect(frequencyResult).toBeFocused();
  await expect
    .poll(() =>
      frequencyResult.evaluate((element) => {
        const rect = element.getBoundingClientRect();
        return rect.top >= 0 && rect.top < window.innerHeight;
      }),
    )
    .toBe(true);

  await page.getByRole("button", { name: "Lugar de las raíces", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: /Lugar de las raíces/ }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: /Respuesta en frecuencia ·/ }),
  ).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Mostrar Lugar de las raíces" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await expect(page.locator("#panel-clasicas .result-box.result-focus")).toBeFocused();

  await page.getByRole("button", { name: "Mostrar Respuesta en frecuencia" }).click();
  await expect(
    page.getByRole("heading", { name: /Respuesta en frecuencia ·/ }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: /Lugar de las raíces/ }),
  ).toHaveCount(0);
});
