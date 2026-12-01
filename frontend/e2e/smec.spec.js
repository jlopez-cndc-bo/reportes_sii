// SMEC sin backend: un error al cargar la estructura del árbol no debe tumbar la aplicación.
import { expect, test } from "@playwright/test";

test("si la estructura falla, SMEC muestra el error y la app sigue en pie", async ({ page }) => {
  await page.route(/\/(api|health)(\/|$|\?)/, (route) =>
    route.fulfill({ status: 404, contentType: "application/json", body: '{"detail":"sin datos en la prueba"}' }));
  await page.route(/\/api\/smec\/estructura/, (route) =>
    route.fulfill({ status: 500, contentType: "application/json", body: '{"detail":"ORA-12541: sin conexión"}' }));
  await page.addInitScript(() => localStorage.setItem("modulo", "smec"));
  await page.goto("/");

  await expect(page.locator(".tree-error", { hasText: "ORA-12541: sin conexión" })).toBeVisible();
  // El reintento con «Recargar el árbol» sigue disponible.
  await expect(page.getByRole("button", { name: "Recargar el árbol" })).toBeVisible();
});
