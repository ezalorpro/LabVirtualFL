import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("la aplicación principal no tiene violaciones graves de accesibilidad", async ({
  page,
}) => {
  await page.goto("/");
  const projectName = `Accesibilidad ${Date.now()}`;
  await page.fill("#project-name", projectName);
  await page.getByRole("button", { name: "Crear proyecto", exact: true }).click();
  await expect(page.locator("#project-select")).not.toHaveValue("");
  await page.getByRole("heading", { name: "Plantas" }).waitFor();

  const results = await new AxeBuilder({ page }).analyze();
  const severe = results.violations.filter(
    (violation) =>
      violation.impact === "serious" ||
      violation.impact === "critical" ||
      violation.impact === "moderate",
  );
  expect(severe).toEqual([]);
});
