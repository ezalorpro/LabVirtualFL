import { expect, type Page } from "@playwright/test";

/**
 * Abre la aplicación y espera al montaje de React. Si Vite está terminando de
 * optimizar dependencias en un arranque en frío, recarga una vez para evitar
 * que la primera prueba se quede esperando sobre una página en blanco.
 */
export async function gotoApp(page: Page, path = "/"): Promise<void> {
  await page.goto(path, { waitUntil: "domcontentloaded" });
  const shell = page.locator("#project-name");
  try {
    await expect(shell).toBeVisible({ timeout: 8_000 });
  } catch {
    await page.reload({ waitUntil: "domcontentloaded" });
    await expect(shell).toBeVisible({ timeout: 20_000 });
  }
}
