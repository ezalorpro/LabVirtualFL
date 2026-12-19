import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import { gotoApp } from "./helpers";

function uniqueName(prefix: string): string {
  return `${prefix} ${Date.now()}-${Math.floor(Math.random() * 10000)}`;
}

async function createProjectViaApi(
  request: APIRequestContext,
  name: string,
): Promise<string> {
  const response = await request.post("/api/v1/projects", { data: { name } });
  expect(response.ok()).toBeTruthy();
  const body = (await response.json()) as { id: string };
  return body.id;
}

async function openProject(page: Page, name: string): Promise<void> {
  await gotoApp(page);
  await expect(page.locator("#project-select option", { hasText: name })).toHaveCount(1);
  await page.selectOption("#project-select", { label: name });
  await openSection(page, "Plantas");
  await expect(page.getByRole("heading", { name: "Plantas" })).toBeVisible();
}

async function openSection(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name, exact: true }).click();
}

async function createTskThreeInputs(
  request: APIRequestContext,
  projectId: string,
): Promise<string> {
  const response = await request.post(
    `/api/v1/projects/${projectId}/fuzzy-systems`,
    {
      data: {
        name: "TSK tres entradas E2E",
        inference_type: "tsk",
        inputs: ["e1", "e2", "e3"].map((name) => ({
          name,
          universe_min: -1,
          universe_max: 1,
          terms: [
            {
              label: "all",
              kind: "trapmf",
              parameters: [-2, -1, 1, 2],
            },
          ],
        })),
        outputs: [{ name: "control", universe_min: -10, universe_max: 10 }],
        rules: [
          {
            antecedents: [
              { variable: "e1", term: "all" },
              { variable: "e2", term: "all" },
              { variable: "e3", term: "all" },
            ],
            consequents: [
              {
                variable: "control",
                kind: "linear",
                constant: 0.5,
                coefficients: { e1: 1, e2: 2, e3: 3 },
                weight: 1,
              },
            ],
          },
        ],
      },
    },
  );
  expect(response.ok()).toBeTruthy();
  return ((await response.json()) as { id: string }).id;
}

async function createTskSystem(
  request: APIRequestContext,
  projectId: string,
  name: string,
): Promise<string> {
  const response = await request.post(
    `/api/v1/projects/${projectId}/fuzzy-systems`,
    {
      data: {
        name,
        inference_type: "tsk",
        inputs: [
          {
            name: "error",
            universe_min: -10,
            universe_max: 10,
            terms: [
              {
                label: "all",
                kind: "trapmf",
                parameters: [-10, -5, 5, 10],
              },
            ],
          },
        ],
        outputs: [
          { name: "control", universe_min: -100, universe_max: 100 },
        ],
        rules: [
          {
            antecedents: [{ variable: "error", term: "all" }],
            consequents: [
              {
                variable: "control",
                kind: "linear",
                constant: 0,
                coefficients: { error: 2 },
                weight: 1,
              },
            ],
          },
        ],
      },
    },
  );
  expect(response.ok()).toBeTruthy();
  return ((await response.json()) as { id: string }).id;
}

async function createDiscretePlant(
  request: APIRequestContext,
  projectId: string,
  name: string,
): Promise<string> {
  const response = await request.post(
    `/api/v1/projects/${projectId}/plants`,
    {
      data: {
        name,
        time_domain: "discrete",
        numerator: [0.5],
        denominator: [1, -0.5],
        sample_time: 0.1,
      },
    },
  );
  expect(response.ok()).toBeTruthy();
  return ((await response.json()) as { id: string }).id;
}

test("flujo de proyecto, planta, sistema difuso, análisis, importación y controlador", async ({
  page,
  request,
}) => {
  const projectName = uniqueName("Proyecto E2E");
  await gotoApp(page);
  await page.fill("#project-name", projectName);
  await page.getByRole("button", { name: "Crear proyecto", exact: true }).click();
  await expect(page.locator("#project-select option:checked")).toHaveText(projectName);
  await openSection(page, "Plantas");

  await page.fill("#plant-name", "TF E2E");
  await page.fill("#plant-delay-seconds", "0.2");
  await page.getByRole("button", { name: "Crear planta", exact: true }).click();
  await expect(page.locator("#plants-title + ul")).toContainText("TF E2E");
  await expect(page.locator("#plants-title + ul")).toContainText("retardo=0.2 s");

  await page.selectOption("#plant-representation", "state_space");
  await page.fill("#plant-name", "SS E2E");
  await page.getByRole("button", { name: "Crear planta", exact: true }).click();
  await expect(page.locator("#plants-title + ul")).toContainText("SS E2E");
  await expect(page.locator("#plants-title + ul")).toContainText("espacio de estados");

  await page.fill("#discretize-sample-time", "0.1");
  await page.selectOption("#discretize-plant", { label: "TF E2E" });
  await page.fill("#discretize-name", "TF E2E discreta");
  await page.selectOption("#discretize-method", "zoh");
  await page.getByRole("button", { name: "Crear planta discreta" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "Planta discreta creada" }),
  ).toBeVisible();
  await expect(page.locator("#plants-title + ul")).toContainText("TF E2E discreta");

  await openSection(page, "Herramientas clásicas");
  await page.selectOption("#classic-plant", { label: "TF E2E (continuous)" });
  await page.getByRole("button", { name: "Respuesta en frecuencia" }).click();
  await expect(
    page.getByRole("heading", { name: /Respuesta en frecuencia/ }),
  ).toBeVisible();
  await page.fill("#classic-save-name", "Bode E2E");
  await page.getByRole("button", { name: "Guardar análisis de frecuencia" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "guardado en el proyecto" }),
  ).toBeVisible();
  await expect(page.getByRole("heading", { name: "Análisis guardados" })).toBeVisible();
  await expect(
    page.locator("section[aria-labelledby='classic-tools-title'] li", {
      hasText: "Bode E2E",
    }),
  ).toBeVisible();

  await openSection(page, "Sistemas difusos");
  await page.getByRole("button", { name: "Crear sistema difuso" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "Sistema creado" }),
  ).toBeVisible();
  await expect(page.locator("#fuzzy-title + ul")).toContainText("Controlador Mamdani");

  await page.getByRole("button", { name: "Editar" }).first().click();
  await page.fill("#fuzzy-name", "Mamdani editado E2E");
  await page.getByRole("button", { name: "Añadir entrada" }).click();
  await page.fill("#input-name-1", "rate");
  await page.getByRole("button", { name: "Actualizar sistema difuso" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "Sistema actualizado" }),
  ).toBeVisible();
  await expect(page.locator("#fuzzy-title + ul")).toContainText("Mamdani editado E2E");

  const legacy = [
    [
      {
        nombre: "error",
        numeroE: 2,
        etiquetas: [
          { nombre: "neg", mf: "gaussmf", definicion: [0.5, -1] },
          { nombre: "pos", mf: "gaussmf", definicion: [0.5, 1] },
        ],
        rango: [-1, 1],
      },
    ],
    [
      {
        nombre: "control",
        numeroE: 2,
        etiquetas: [
          { nombre: "neg", mf: "trimf", definicion: [-1, -1, 0] },
          { nombre: "pos", mf: "trimf", definicion: [0, 1, 1] },
        ],
        rango: [-1, 1],
        metodo: "centroid",
      },
    ],
    [
      [
        [["neg", 0, false]],
        [["neg", 0, 1]],
        true,
      ],
      [
        [["pos", 0, false]],
        [["pos", 0, 1]],
        true,
      ],
    ],
  ];
  await page.setInputFiles("#fuzzy-import-file", {
    name: "legado.json",
    mimeType: "application/json",
    buffer: Buffer.from(JSON.stringify(legacy)),
  });
  await page.getByRole("button", { name: "Previsualizar importación" }).click();
  await expect(page.getByText("Vista previa ·")).toBeVisible();
  await expect(page.getByText(/resolución 501/)).toBeVisible();
  await page.getByRole("button", { name: "Importar como sistema nuevo" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "Sistema importado" }),
  ).toBeVisible();

  await page.selectOption("#evaluate-system", { label: "Mamdani editado E2E" });
  await page.fill("#evaluate-error", "1");
  await page.fill("#evaluate-rate", "0.5");
  await page.getByRole("button", { name: "Evaluar" }).click();
  await expect(page.getByText("Salidas:")).toBeVisible();

  await openSection(page, "Controladores");
  await page.selectOption("#controller-kind", "hybrid");
  await page.getByRole("button", { name: "Plantilla PID con saturación" }).click();
  await page.fill("#controller-name", "Híbrido E2E");
  await page.getByRole("button", { name: "Crear controlador" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "Controlador creado" }),
  ).toBeVisible();
  await expect(page.locator("#controllers-title + ul")).toContainText("Híbrido E2E");
  await expect(page.locator("#controllers-title + ul")).toContainText("hybrid");

  await openSection(page, "Simulaciones");
  await page.fill("#simulation-name", "Simulación E2E");
  await page.selectOption("#simulation-plant", { label: "TF E2E" });
  await page.selectOption("#simulation-controller", { label: "Híbrido E2E (hybrid)" });
  await page.fill("#simulation-horizon", "0.2");
  await page.fill("#simulation-step", "0.1");
  await page.selectOption("#simulation-solver-method", "RK23");
  await page.fill("#simulation-solver-rtol", "1e-5");
  await page.getByLabel("Activar bloque de actuador").check();
  await page.fill("#actuator-max", "0.5");
  await page.getByRole("button", { name: "Crear y encolar simulación" }).click();
  await expect(
    page.locator("table", { hasText: "Historial de simulaciones" }).locator("tbody tr").first(),
  ).toContainText("succeeded", { timeout: 30_000 });
  await page.getByRole("button", { name: /Ver simulación/ }).first().click();
  await expect(
    page.getByRole("columnheader", { name: "Control aplicado" }),
  ).toBeVisible();
  await expect(page.getByText("Cargando detalle de la simulación…")).toHaveCount(0);
  await page.getByText("Configuración usada").click();
  await expect(page.locator("#panel-simulaciones pre")).toContainText('"method": "RK23"');
});

test("superficie de tres entradas con mapa de calor y comparación con exportación", async ({
  page,
  request,
}) => {
  const projectName = uniqueName("Superficie E2E");
  const projectId = await createProjectViaApi(request, projectName);
  await createTskThreeInputs(request, projectId);
  const plantId = await createDiscretePlant(request, projectId, "Planta E2E");
  const fuzzyId = await createTskSystem(request, projectId, "TSK control E2E");
  const controllerResponse = await request.post(
    `/api/v1/projects/${projectId}/controllers`,
    {
      data: {
        name: "Control difuso E2E",
        kind: "fuzzy",
        definition: {
          fuzzy_system_id: fuzzyId,
          input_map: { error: "error" },
          output_variable: "control",
        },
      },
    },
  );
  expect(controllerResponse.ok()).toBeTruthy();
  const controllerId = ((await controllerResponse.json()) as { id: string }).id;
  const simulationIds: string[] = [];
  for (const horizon of [0.3, 0.5]) {
    const simulation = await request.post(
      `/api/v1/projects/${projectId}/simulations`,
      {
        data: {
          name: `Simulación ${horizon}`,
          plant_id: plantId,
          controller_id: controllerId,
          horizon,
          step: 0.1,
        },
      },
    );
    expect(simulation.ok()).toBeTruthy();
    simulationIds.push(((await simulation.json()) as { id: string }).id);
  }
  await expect
    .poll(
      async () => {
        const statuses = await Promise.all(
          simulationIds.map(async (id) => {
            const response = await request.get(`/api/v1/simulations/${id}`);
            return ((await response.json()) as { status: string }).status;
          }),
        );
        return statuses;
      },
      { timeout: 30_000 },
    )
    .toEqual(["succeeded", "succeeded"]);

  await openProject(page, projectName);
  await openSection(page, "Sistemas difusos");
  await page.selectOption("#surface-system", {
    label: "TSK tres entradas E2E (tsk)",
  });
  await expect(page.locator("#surface-x")).toHaveValue("e1");
  await expect(page.locator("#surface-y")).toHaveValue("e2");
  await page.fill("#surface-fixed-e3", "0.5");
  await page.fill("#surface-resolution", "5");
  await page.getByRole("button", { name: "Calcular superficie" }).click();
  await expect(
    page.getByRole("heading", { name: /Superficie de respuesta ·/ }),
  ).toBeVisible();
  await expect(page.getByRole("img", { name: /Superficie 3D de control/ })).toBeVisible();
  await page.getByRole("button", { name: "Vista superior" }).click();
  await expect(page.getByLabel("Inclinación")).toHaveValue("85");
  const surfaceImage = page.getByRole("img", { name: /Superficie 3D de control/ });
  await surfaceImage.focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.getByLabel("Giro horizontal")).toHaveValue("5");
  await page.getByRole("button", { name: "Mapa de calor" }).click();
  await expect(page.getByRole("img", { name: /Mapa de calor/ })).toBeVisible();
  await expect(page.getByText(/Entradas fijas: e3=0.5/)).toBeVisible();
  await expect(page.locator("table caption", { hasText: "Superficie de control" })).toBeVisible();

  await openSection(page, "Comparación");
  const compareButton = page.getByRole("button", { name: "Comparar seleccionadas" });
  await compareButton.scrollIntoViewIfNeeded();
  await compareButton.click();
  await expect(page.getByRole("heading", { name: "Resultado de la comparación" })).toBeVisible();
  await expect(page.getByRole("img", { name: /Superposición de salida/ })).toBeVisible();
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Exportar comparación JSON" }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toContain("comparison.json");
  const csvDownloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Exportar comparación CSV" }).click();
  const csvDownload = await csvDownloadPromise;
  expect(csvDownload.suggestedFilename()).toContain("comparison.csv");
});
