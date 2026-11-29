// Cabeceras de caché para una CDN y de seguridad (spec 003, US4 escenario 4; FR-015, SC-007).
import { expect, test } from '@playwright/test';

test('la página principal se revalida y los archivos con huella son inmutables', async ({
  request,
}) => {
  const inicio = await request.get('/');
  expect(inicio.status()).toBe(200);
  expect(inicio.headers()['cache-control']).toBe('no-cache');
  expect(inicio.headers()['x-content-type-options']).toBe('nosniff');

  // Una ruta de la SPA también devuelve index.html revalidado.
  const ruta = await request.get('/bandeja');
  expect(ruta.headers()['cache-control']).toBe('no-cache');

  const html = await inicio.text();
  const archivos = [...html.matchAll(/\/assets\/[\w.-]+-[\w-]{8,}\.(?:js|css)/g)].map((m) => m[0]);
  expect(archivos.length).toBeGreaterThanOrEqual(2);
  for (const archivo of archivos) {
    const respuesta = await request.get(archivo);
    expect(respuesta.status(), archivo).toBe(200);
    expect(respuesta.headers()['cache-control']).toBe('public, max-age=31536000, immutable');
  }

  // Un archivo con huella que no existe es 404 (no cae en index.html).
  const inexistente = await request.get('/assets/no-existe-12345678.js');
  expect(inexistente.status()).toBe(404);
});

test('la API no se puede cachear en una CDN compartida', async ({ request }) => {
  const sinSesion = await request.get('/api/v1/requerimientos');
  expect(sinSesion.status()).toBe(401);
  expect(sinSesion.headers()['cache-control']).toBe('no-store');

  const salud = await request.get('/health');
  expect(salud.status()).toBe(200);
  expect(salud.headers()['cache-control']).toBe('no-store');
});
