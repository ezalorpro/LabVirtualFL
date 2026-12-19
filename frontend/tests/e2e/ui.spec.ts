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

test("entorno Workbench IDE: tema dual persistente, canvas del lazo, drill-down y split", async ({
  page,
  request,
}) => {
  const projectName = `Workbench E2E ${Date.now()}`;
  const projectResponse = await request.post("/api/v1/projects", {
    data: { name: projectName },
  });
  expect(projectResponse.ok()).toBeTruthy();
  const projectId = ((await projectResponse.json()) as { id: string }).id;

  const plantResponse = await request.post(`/api/v1/projects/${projectId}/plants`, {
    data: {
      name: "Planta IDE",
      time_domain: "continuous",
      numerator: [1],
      denominator: [1, 2, 1],
    },
  });
  expect(plantResponse.ok()).toBeTruthy();

  const controllerResponse = await request.post(
    `/api/v1/projects/${projectId}/controllers`,
    {
      data: {
        name: "Híbrido IDE",
        kind: "hybrid",
        definition: {
          output: "sat_out",
          blocks: [
            { id: "pid_main", type: "pid", input: "error", kp: 2, ki: 0.5, kd: 0.2 },
            { id: "sat_out", type: "saturation", input: "pid_main", minimum: -5, maximum: 5 },
          ],
        },
      },
    },
  );
  expect(controllerResponse.ok()).toBeTruthy();

  await gotoApp(page);
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  const themeToggle = page.getByRole("button", { name: "Cambiar tema visual" });
  await themeToggle.click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(themeToggle).toContainText("Claro Aula");

  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await themeToggle.click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");

  await expect(page.locator("#project-select option", { hasText: projectName })).toHaveCount(1);
  await page.selectOption("#project-select", { label: projectName });

  await page.getByRole("button", { name: "Canvas del Lazo", exact: true }).click();
  await expect(page).toHaveURL(/#lazo$/);
  await expect(page.getByRole("heading", { name: "Canvas del Lazo" })).toBeVisible();

  await page.getByRole("button", { name: "Inspeccionar bloque Planta" }).click();
  await expect(page.locator(".inspector-pane")).toContainText("Planta IDE");

  await page.getByRole("button", { name: "Entrar al controlador ↘" }).click();
  await expect(page.locator(".canvas-breadcrumbs")).toContainText("Híbrido IDE");
  await page.getByRole("button", { name: /Sub-bloque sat_out/ }).click();
  await expect(page.locator(".inspector-pane")).toContainText("Sub-bloque: sat_out");

  await page.getByRole("button", { name: "← Volver al lazo" }).click();
  await expect(page.getByRole("button", { name: "Inspeccionar bloque Controlador" })).toBeVisible();

  await page.getByRole("button", { name: "Plantas", exact: true }).click();
  await page.getByRole("button", { name: "Split 50/50" }).click();
  await expect(page.locator(".split-grid")).toBeVisible();
  await expect(page.locator(".loop-canvas-compact")).toBeVisible();

  await expect(page.locator(".activity-bar button")).toHaveCount(3);
  await expect(page.locator(".editor-tabs")).toHaveCount(0);

  const toggleExplorer = page.getByRole("button", { name: "Alternar explorador" });
  await toggleExplorer.click();
  const editorTabs = page.locator(".editor-tabs");
  await expect(editorTabs).toBeVisible();
  const tabsHeight = await editorTabs.evaluate((element) => element.getBoundingClientRect().height);
  expect(tabsHeight).toBeGreaterThanOrEqual(32);

  await editorTabs.getByRole("tab", { name: "Comparación" }).click();
  await expect(page).toHaveURL(/#comparacion$/);
  await expect(page.getByRole("heading", { name: "Comparación de ejecuciones" })).toBeVisible();

  await toggleExplorer.click();
  await expect(page.locator(".editor-tabs")).toHaveCount(0);
});

test("osciloscopio escala en relación 1:1 y dock se redimensiona con cursor y persistencia", async ({
  page,
  request,
}) => {
  await page.setViewportSize({ width: 1280, height: 760 });
  const projectName = `Dock E2E ${Date.now()}`;
  const projectResponse = await request.post("/api/v1/projects", {
    data: { name: projectName },
  });
  expect(projectResponse.ok()).toBeTruthy();
  const projectId = ((await projectResponse.json()) as { id: string }).id;

  const plantResponse = await request.post(`/api/v1/projects/${projectId}/plants`, {
    data: {
      name: "Planta Dock",
      time_domain: "continuous",
      numerator: [1],
      denominator: [1, 1],
    },
  });
  expect(plantResponse.ok()).toBeTruthy();
  const plantId = ((await plantResponse.json()) as { id: string }).id;

  const controllerResponse = await request.post(
    `/api/v1/projects/${projectId}/controllers`,
    {
      data: {
        name: "PID Dock",
        kind: "pid",
        definition: { kp: 2, ki: 0.5, kd: 0 },
      },
    },
  );
  expect(controllerResponse.ok()).toBeTruthy();
  const controllerId = ((await controllerResponse.json()) as { id: string }).id;

  const simResponse = await request.post(`/api/v1/projects/${projectId}/simulations`, {
    data: {
      name: "Sim Dock",
      plant_id: plantId,
      controller_id: controllerId,
      horizon: 1,
      step: 0.1,
    },
  });
  expect(simResponse.ok()).toBeTruthy();
  const simId = ((await simResponse.json()) as { id: string }).id;

  await expect
    .poll(
      async () => {
        const res = await request.get(`/api/v1/simulations/${simId}`);
        return ((await res.json()) as { status: string }).status;
      },
      { timeout: 30_000 },
    )
    .toBe("succeeded");

  await openProjectByName(page, projectName);

  const dockBody = page.locator(".dock-body");
  const scopeSvg = page.locator(".workbench-dock .plot-svg");
  await expect(scopeSvg).toBeVisible({ timeout: 15_000 });

  await expect
    .poll(async () => {
      const viewBox = await scopeSvg.getAttribute("viewBox");
      return Number(viewBox?.split(" ")[2] ?? "0");
    })
    .toBeGreaterThan(640);

  const initialHeight = await dockBody.evaluate(
    (element) => element.getBoundingClientRect().height,
  );
  const initialSvgBox = await scopeSvg.boundingBox();
  expect(initialSvgBox).not.toBeNull();
  expect(initialSvgBox!.height).toBeLessThanOrEqual(initialHeight);

  const resizer = page.getByRole("separator", { name: "Redimensionar altura del dock" });
  const resizerBox = await resizer.boundingBox();
  expect(resizerBox).not.toBeNull();
  const startX = resizerBox!.x + resizerBox!.width / 2;
  const startY = resizerBox!.y + resizerBox!.height / 2;

  await page.mouse.move(startX, startY);
  await page.mouse.down();
  await page.mouse.move(startX, startY - 120, { steps: 6 });
  await page.mouse.up();

  await expect
    .poll(async () =>
      dockBody.evaluate((element) => Math.round(element.getBoundingClientRect().height)),
    )
    .toBeGreaterThan(initialHeight + 80);

  const draggedHeight = await dockBody.evaluate((element) =>
    Math.round(element.getBoundingClientRect().height),
  );
  const storedAfterDrag = await page.evaluate(() =>
    window.localStorage.getItem("labvirtual-dock-height"),
  );
  expect(Number(storedAfterDrag)).toBe(draggedHeight);

  await page.reload();
  await expect(page.locator("#project-select option", { hasText: projectName })).toHaveCount(1);
  await page.selectOption("#project-select", { label: projectName });
  await expect(dockBody).toBeVisible();
  await expect
    .poll(async () =>
      dockBody.evaluate((element) => Math.round(element.getBoundingClientRect().height)),
    )
    .toBe(draggedHeight);

  await page.getByRole("button", { name: "Expandir", exact: true }).click();
  await expect(page.getByRole("button", { name: "Restaurar", exact: true })).toBeVisible();
  await expect
    .poll(async () =>
      dockBody.evaluate((element) => Math.round(element.getBoundingClientRect().height)),
    )
    .toBeGreaterThan(draggedHeight);

  await page.getByRole("button", { name: "Restaurar", exact: true }).click();
  await expect
    .poll(async () =>
      dockBody.evaluate((element) => Math.round(element.getBoundingClientRect().height)),
    )
    .toBe(240);
});

test("Corte 3: señales avanzadas con perturbación/ruido, ZN lazo abierto, FAM 2D y visor de reglas", async ({
  page,
  request,
}) => {
  const projectName = `Corte3 E2E ${Date.now()}`;
  const projectResponse = await request.post("/api/v1/projects", {
    data: { name: projectName },
  });
  expect(projectResponse.ok()).toBeTruthy();
  const projectId = ((await projectResponse.json()) as { id: string }).id;

  const plantResponse = await request.post(`/api/v1/projects/${projectId}/plants`, {
    data: {
      name: "Planta Corte3",
      time_domain: "continuous",
      numerator: [1],
      denominator: [1, 1],
    },
  });
  expect(plantResponse.ok()).toBeTruthy();

  const controllerResponse = await request.post(
    `/api/v1/projects/${projectId}/controllers`,
    {
      data: {
        name: "PID Corte3",
        kind: "pid",
        definition: { kp: 1.5, ki: 0.5, kd: 0 },
      },
    },
  );
  expect(controllerResponse.ok()).toBeTruthy();

  const fuzzyResponse = await request.post(
    `/api/v1/projects/${projectId}/fuzzy-systems`,
    {
      data: {
        name: "Mamdani FAM E2E",
        inference_type: "mamdani",
        inputs: [
          {
            name: "error",
            universe_min: -1,
            universe_max: 1,
            terms: [
              { label: "neg", kind: "trimf", parameters: [-1, -1, 1] },
              { label: "pos", kind: "trimf", parameters: [-1, 1, 1] },
            ],
          },
          {
            name: "d_error",
            universe_min: -1,
            universe_max: 1,
            terms: [
              { label: "neg", kind: "trimf", parameters: [-1, -1, 1] },
              { label: "pos", kind: "trimf", parameters: [-1, 1, 1] },
            ],
          },
        ],
        outputs: [
          {
            name: "control",
            universe_min: -1,
            universe_max: 1,
            defuzz_method: "centroid",
            terms: [
              { label: "low", kind: "trimf", parameters: [-1, -1, 0] },
              { label: "mid", kind: "trimf", parameters: [-0.5, 0, 0.5] },
              { label: "high", kind: "trimf", parameters: [0, 1, 1] },
            ],
          },
        ],
        rules: [
          {
            label: "R1",
            connector: "and",
            enabled: true,
            antecedents: [
              { variable: "error", term: "neg", negated: false },
              { variable: "d_error", term: "neg", negated: false },
            ],
            consequents: [{ variable: "control", term: "low", weight: 1 }],
          },
          {
            label: "R2",
            connector: "and",
            enabled: true,
            antecedents: [
              { variable: "error", term: "pos", negated: false },
              { variable: "d_error", term: "pos", negated: false },
            ],
            consequents: [{ variable: "control", term: "high", weight: 1 }],
          },
        ],
      },
    },
  );
  expect(fuzzyResponse.ok()).toBeTruthy();

  await openProjectByName(page, projectName);

  // 1. Ziegler-Nichols open loop (FOPDT)
  await page.getByRole("button", { name: "Herramientas clásicas", exact: true }).click();
  await page.selectOption("#tuning-method", "ziegler_nichols_open_loop");
  await expect(page.locator("#fopdt-gain")).toBeVisible();
  await page.getByRole("button", { name: "Calcular ganancias" }).click();
  await expect(
    page.getByRole("heading", { name: "Ganancias · ziegler_nichols_open_loop" }),
  ).toBeVisible();
  await expect(page.locator("#panel-clasicas .result-box")).toContainText("Kp");

  // 2. FAM 2D matrix editor + Rule Viewer
  await page.getByRole("button", { name: "Sistemas difusos", exact: true }).click();
  await page.locator("#fuzzy-title + ul").getByRole("button", { name: "Editar" }).first().click();
  await expect(page.getByRole("button", { name: "Matriz FAM 2D" })).toBeEnabled();
  await page.getByRole("button", { name: "Matriz FAM 2D" }).click();
  await expect(page.locator(".fam-table")).toBeVisible();
  await page
    .getByLabel("Si error es neg y d_error es pos entonces control")
    .selectOption("mid");
  await expect(page.locator(".fam-coverage")).toContainText("3 / 4");
  await page.getByRole("button", { name: "Lista de reglas" }).click();
  await expect(page.locator("legend", { hasText: "Reglas (3)" })).toBeVisible();
  await page.getByRole("button", { name: "Actualizar sistema difuso" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "Sistema actualizado" }),
  ).toBeVisible();

  await page.selectOption("#evaluate-system", { label: "Mamdani FAM E2E" });
  await page.fill("#evaluate-error", "0.2");
  await page.fill("#evaluate-d_error", "-0.1");
  await page.getByRole("button", { name: "Evaluar" }).click();
  await expect(page.locator(".rule-viewer")).toBeVisible({ timeout: 15_000 });
  await expect(
    page.getByRole("img", { name: /Curva agregada · control/ }),
  ).toBeVisible();
  await expect(page.locator(".rule-bar-row")).toHaveCount(3);

  // 3. Sine reference + disturbance + reproducible sensor noise
  await page.getByRole("button", { name: "Simulaciones", exact: true }).click();
  await page.fill("#simulation-name", "Sim Senoidal Corte3");
  await page.selectOption("#simulation-ref-kind", "sine");
  await page.fill("#simulation-ref-amplitude", "0.8");
  await page.fill("#simulation-ref-freq", "0.5");
  await page.getByLabel("Activar perturbación").check();
  await page.selectOption("#disturbance-target", "plant_input");
  await page.fill("#disturbance-amplitude", "0.15");
  await page.getByLabel("Activar ruido de sensor").check();
  await page.fill("#noise-std", "0.01");
  await page.fill("#noise-seed", "7");
  const createSimPromise = page.waitForResponse(
    (response) =>
      response.url().includes("/simulations") && response.request().method() === "POST",
  );
  await page.getByRole("button", { name: "Crear y encolar simulación" }).click();
  const createSimRes = await createSimPromise;
  expect(createSimRes.status(), await createSimRes.text()).toBe(202);
  await expect(
    page.locator("table", { hasText: "Historial de simulaciones" }).locator("tbody tr").first(),
  ).toContainText("succeeded", { timeout: 30_000 });
  await page.getByRole("button", { name: /Ver simulación/ }).first().click();
  await expect(page.locator("#panel-simulaciones .metrics-list")).toContainText(
    "Sobreimpulso (%)",
  );
  await page.getByText("Configuración usada").click();
  const snapshotPre = page.locator("#panel-simulaciones pre");
  await expect(snapshotPre).toContainText('"kind": "sine"');
  await expect(snapshotPre).toContainText('"disturbance"');
  await expect(snapshotPre).toContainText('"sensor_noise"');
});

test("Corte 4: particiones, auditoría de cobertura, Gang of Four, barrido PID, CRUD e informe", async ({
  page,
  request,
}) => {
  const projectName = `Corte4 E2E ${Date.now()}`;
  const projectResponse = await request.post("/api/v1/projects", {
    data: { name: projectName },
  });
  expect(projectResponse.ok()).toBeTruthy();
  const projectId = ((await projectResponse.json()) as { id: string }).id;

  const plantResponse = await request.post(`/api/v1/projects/${projectId}/plants`, {
    data: {
      name: "Planta Cero",
      time_domain: "continuous",
      numerator: [1, 2],
      denominator: [1, 3, 2],
    },
  });
  expect(plantResponse.ok()).toBeTruthy();

  await openProjectByName(page, projectName);

  // 1. Rename project + export Markdown report
  await page.getByRole("button", { name: "Renombrar proyecto" }).click();
  await page.fill("#overview-project-name", `${projectName} Renombrado`);
  await page.getByRole("button", { name: "Guardar proyecto" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "Proyecto actualizado." }),
  ).toBeVisible();
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Exportar informe (.md)" }).click();
  const mdDownload = await downloadPromise;
  expect(mdDownload.suggestedFilename()).toContain(".md");

  // 2. Classic tools: Root locus with open-loop zeros, Gang of Four, parametric sweep, create PID in 1 click
  await page.getByRole("button", { name: "Herramientas clásicas", exact: true }).click();
  await page.getByRole("button", { name: "Lugar de las raíces" }).click();
  await expect(page.getByText("Ceros en lazo abierto")).toBeVisible();

  await page.getByRole("button", { name: "Calcular Gang of Four" }).click();
  await expect(page.getByText("Pico Ms = máx |S|")).toBeVisible();

  await page.getByRole("button", { name: "Ejecutar barrido" }).click();
  await expect(page.getByRole("heading", { name: "Barrido de kp" })).toBeVisible();

  await page.selectOption("#tuning-method", "ziegler_nichols_open_loop");
  await page.getByRole("button", { name: "Calcular ganancias" }).click();
  await page.getByRole("button", { name: "Crear controlador PID" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "Controlador PID creado:" }),
  ).toBeVisible();

  // 3. Fuzzy systems: uniform partition 5 + create + coverage audit + archive confirmation
  await page.getByRole("button", { name: "Sistemas difusos", exact: true }).click();
  await page
    .getByRole("group", { name: /Partición uniforme para error/ })
    .getByRole("button", { name: "Partición 5" })
    .click();
  await expect(
    page.getByRole("status").filter({ hasText: "Partición uniforme de 5 términos" }),
  ).toBeVisible();

  const fuzzyCreated = await request.post(`/api/v1/projects/${projectId}/fuzzy-systems`, {
    data: {
      name: "Mamdani Hueco C4",
      inference_type: "mamdani",
      inputs: [
        {
          name: "error",
          universe_min: -10,
          universe_max: 10,
          terms: [
            { label: "neg", kind: "trimf", parameters: [-10, -10, -2] },
            { label: "pos", kind: "trimf", parameters: [2, 10, 10] },
          ],
        },
      ],
      outputs: [
        {
          name: "control",
          universe_min: -5,
          universe_max: 5,
          defuzz_method: "centroid",
          terms: [
            { label: "low", kind: "trimf", parameters: [-5, -5, 0] },
            { label: "high", kind: "trimf", parameters: [0, 5, 5] },
          ],
        },
      ],
      rules: [
        {
          antecedents: [{ variable: "error", term: "neg" }],
          consequents: [{ variable: "control", term: "low", weight: 1 }],
        },
        {
          antecedents: [{ variable: "error", term: "pos" }],
          consequents: [{ variable: "control", term: "high", weight: 1 }],
        },
      ],
    },
  });
  expect(fuzzyCreated.ok()).toBeTruthy();
  await page.reload();
  await expect(page.locator("#project-select option", { hasText: `${projectName} Renombrado` })).toHaveCount(1);
  await page.selectOption("#project-select", { label: `${projectName} Renombrado` });
  await page.getByRole("button", { name: "Sistemas difusos", exact: true }).click();
  await page.selectOption("#evaluate-system", { label: "Mamdani Hueco C4" });
  await page.getByRole("button", { name: "Auditar cobertura de reglas" }).click();
  await expect(page.locator(".coverage-summary")).toContainText("Cobertura de reglas:");
  await expect(page.locator(".coverage-summary")).toContainText("sin regla activa");

  // Archive fuzzy system with inline 2-click confirm
  await page.getByRole("button", { name: "Archivar Mamdani Hueco C4" }).click();
  await page.getByRole("group", { name: "Confirmar Archivar" }).getByRole("button", { name: "Confirmar" }).click();
  await expect(page.locator("#fuzzy-title + ul")).toHaveCount(0);
});
