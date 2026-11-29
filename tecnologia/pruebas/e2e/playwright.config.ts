// Pruebas del navegador del SGA (incremento 003, research §4; constitución v1.4.0, principio VI).
// Solo Chromium y un worker: el flujo depende del paso anterior y comparte la base de la demo.
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './pruebas',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 90_000,
  expect: { timeout: 10_000 },
  forbidOnly: !!process.env.CI,
  reporter: [['list'], ['html', { open: 'never', outputFolder: 'playwright-report' }]],
  use: {
    baseURL: process.env.E2E_URL ?? 'http://localhost:8080',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    // Certificado autofirmado cuando E2E_URL apunta a https://localhost:8443.
    ignoreHTTPSErrors: true,
    locale: 'es-PE',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
