// Pruebas de interfaz de «Monitores» sobre el build (vite preview), sin backend ni Oracle:
// la API se responde con datos reales guardados en e2e/fixtures (oct-2026 y año 2026).
import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";

const fixture = (nombre) => readFileSync(new URL(`./fixtures/${nombre}.json`, import.meta.url), "utf-8");
const json = (body) => ({ status: 200, contentType: "application/json", body });

test.beforeEach(async ({ page }) => {
  // Los demás módulos también se montan: cualquier otra llamada responde 404 y no afecta a Monitores.
  await page.route(/\/(api|health)(\/|$|\?)/, (route) =>
    route.fulfill({ status: 404, contentType: "application/json", body: '{"detail":"sin datos en la prueba"}' }));
  await page.route(/\/api\/tablero\/inicio/, (route) => {
    const anio = new URL(route.request().url()).searchParams.get("periodo") === "anio";
    return route.fulfill(json(fixture(anio ? "inicio-anio" : "inicio-2026-10")));
  });
  await page.route(/\/api\/tablero\/dia/, (route) => route.fulfill(json(fixture("dia-2026-10-21"))));
  await page.route(/\/api\/tablero\/ahora/, (route) => route.fulfill(json(JSON.stringify({
    generado: "2026-11-01T10:00:00", smec_ultimo_dia: "2026-10-31", hfd: null, alertas: [],
  }))));
  await page.goto("/#/");
});

test("muestra las tres tarjetas principales con su gráfico", async ({ page }) => {
  await expect(page.getByRole("heading", { name: "Indicadores de oct-2026" })).toBeVisible();
  for (const nombre of ["Potencia de punta", "Disponibilidad del parque generador", "Energía no suministrada"]) {
    await expect(page.getByRole("heading", { level: 3, name: nombre, exact: true })).toBeVisible();
  }
  await expect(page.locator(".mon-cifra--hero").first()).toContainText("1.808 MW");
  // Highcharts dibujó los gráficos de 12 meses (y el del día de punta).
  await expect(page.locator(".mon-lamina .highcharts-root").first()).toBeVisible();
  expect(await page.locator(".mon-lamina .highcharts-root").count()).toBeGreaterThanOrEqual(4);
  // Indicador neutro (punta) en gris; disponibilidad mejora (verde).
  await expect(page.locator(".mon-chip--neutro", { hasText: "vs oct-2025" }).first()).toBeVisible();
  await expect(page.locator(".mon-chip--mejor", { hasText: "8,31 pp vs sep-2026" })).toBeVisible();
});

test("el cambio de periodo pide y muestra el año", async ({ page }) => {
  await expect(page.getByRole("heading", { name: "Indicadores de oct-2026" })).toBeVisible();
  const pedido = page.waitForRequest((r) => r.url().includes("/api/tablero/inicio?periodo=anio"));
  await page.getByRole("button", { name: "Año", exact: true }).click();
  await pedido;
  await expect(page.getByRole("button", { name: "Año", exact: true })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByRole("heading", { name: /^Indicadores de 2026/ })).toBeVisible();
});

test("descarga la lámina PNG de los indicadores", async ({ page }) => {
  await expect(page.locator(".mon-lamina .highcharts-root").first()).toBeVisible();
  const descarga = page.waitForEvent("download");
  await page.getByRole("button", { name: "Descargar lámina PNG de los indicadores" }).click();
  const archivo = await descarga;
  expect(archivo.suggestedFilename()).toBe("monitores-oct-2026.png");
  const png = readFileSync(await archivo.path());
  expect(png.subarray(1, 4).toString()).toBe("PNG");
  expect(png.length).toBeGreaterThan(50_000);
});

test("el tema oscuro se activa, se recuerda al recargar y rehace los gráficos", async ({ page }) => {
  const tema = () => page.evaluate(() => document.documentElement.dataset.theme);
  expect(await tema()).toBe("light");
  await page.getByRole("checkbox", { name: "Modo oscuro" }).check();
  expect(await tema()).toBe("dark");
  await page.reload();
  // El script de index.html lo aplica antes de que React monte (sin destello).
  expect(await tema()).toBe("dark");
  await expect(page.getByRole("checkbox", { name: "Modo oscuro" })).toBeChecked();
  await expect(page.locator(".mon-lamina .highcharts-root").first()).toBeVisible();
});

test("con tema oscuro la lámina se descarga igual y la pantalla vuelve a oscuro", async ({ page }) => {
  await page.getByRole("checkbox", { name: "Modo oscuro" }).check();
  await expect(page.locator(".mon-lamina .highcharts-root").first()).toBeVisible();
  const descarga = page.waitForEvent("download");
  await page.getByRole("button", { name: "Descargar lámina PNG de los indicadores" }).click();
  const archivo = await descarga;
  expect(readFileSync(await archivo.path()).length).toBeGreaterThan(50_000);
  await expect.poll(() => page.evaluate(() => document.documentElement.dataset.theme)).toBe("dark");
});

test("la paleta coral se activa, se recuerda y combina con el tema oscuro", async ({ page }) => {
  const attr = (n) => page.evaluate((k) => document.documentElement.dataset[k] ?? null, n);
  expect(await attr("paleta")).toBeNull();
  await page.getByRole("combobox", { name: "Paleta" }).selectOption("coral");
  expect(await attr("paleta")).toBe("coral");
  await page.reload();
  expect(await attr("paleta")).toBe("coral");
  await page.getByRole("checkbox", { name: "Modo oscuro" }).check();
  const brand = await page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue("--brand").trim());
  expect(brand).toBe("#fb8a5c");
  await page.getByRole("combobox", { name: "Paleta" }).selectOption("teal");
  expect(await attr("paleta")).toBeNull();
});
