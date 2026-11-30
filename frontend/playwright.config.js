/* global process */
// Pruebas de interfaz (e2e/). Corre sobre el build con `vite preview`; la API se simula en cada test.
// Usa el navegador ya instalado (Edge en Windows, Chrome en Linux/CI): no descarga navegadores.
import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL: "http://127.0.0.1:4173",
    channel: process.platform === "win32" ? "msedge" : "chrome",
    viewport: { width: 1440, height: 1000 },
    locale: "es-BO",
    acceptDownloads: true,
    screenshot: "only-on-failure",
  },
  webServer: {
    command: "npm run build && npm run preview -- --host 127.0.0.1 --port 4173 --strictPort",
    url: "http://127.0.0.1:4173",
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
});
