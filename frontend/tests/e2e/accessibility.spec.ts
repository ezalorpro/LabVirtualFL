import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { gotoApp } from "./helpers";

async function expectNoSevereViolations(page: Page): Promise<void> {
  const results = await new AxeBuilder({ page }).analyze();
  const severe = results.violations.filter(
    (violation) =>
      violation.impact === "serious" ||
      violation.impact === "critical" ||
      violation.impact === "moderate",
  );
  expect(severe).toEqual([]);
}

test("la aplicación principal no tiene violaciones graves de accesibilidad", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await gotoApp(page);
  const projectName = `Accesibilidad ${Date.now()}`;
  await page.fill("#project-name", projectName);
  await page.getByRole("button", { name: "Crear proyecto", exact: true }).click();
  await expect(page.locator("#project-select")).not.toHaveValue("");

  const sections = [
    "Resumen",
    "Canvas del Lazo",
    "Plantas",
    "Sistemas difusos",
    "Controladores",
    "Simulaciones",
    "Comparación",
    "Herramientas clásicas",
    "Ejemplos",
  ];

  for (const section of sections) {
    const navButton = page.getByRole("button", { name: section, exact: true });
    await navButton.click();
    await expect(navButton).toHaveAttribute("aria-current", "page");
    await expectNoSevereViolations(page);
  }

  await page.getByRole("button", { name: "Plantas", exact: true }).click();
  await page.fill("#plant-name", `Planta Axe ${Date.now()}`);
  await page.getByRole("button", { name: "Crear planta", exact: true }).click();
  await expect(page.getByRole("button", { name: "Crear planta", exact: true })).toBeEnabled();
  await expect(
    page.getByRole("img", { name: /Respuesta al escalón ·/ }),
  ).toBeVisible({ timeout: 15_000 });
  await expectNoSevereViolations(page);
  await page.getByRole("button", { name: "Herramientas clásicas", exact: true }).click();
  await page.getByRole("button", { name: "Respuesta en frecuencia" }).click();
  await expect(
    page.getByRole("heading", { name: /Respuesta en frecuencia/ }),
  ).toBeVisible();
  await expectNoSevereViolations(page);

  await page.getByRole("button", { name: "Cambiar tema visual" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.getByRole("button", { name: "Canvas del Lazo", exact: true }).click();
  await expectNoSevereViolations(page);
  await page.getByRole("button", { name: "Simulaciones", exact: true }).click();
  await page.selectOption("#simulation-ref-kind", "pulse");
  await page.getByLabel("Activar perturbación").check();
  await page.getByLabel("Activar ruido de sensor").check();
  await expectNoSevereViolations(page);
  await page.getByRole("button", { name: "Resumen", exact: true }).click();
  await expectNoSevereViolations(page);
});
