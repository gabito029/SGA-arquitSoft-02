// Aislamiento entre Divisiones y bloqueo del COLOGE (spec 003, US1 escenarios 5–6; FR-002).
import { expect, test } from '@playwright/test';
import { cerrar, iniciarSesion, registrarYEnviar } from '../apoyo/sesion';

test('el jefe de logística de la 2.ª División no ve una solicitud de la 1.ª', async ({
  browser,
}) => {
  const oficial = await iniciarSesion(browser, 'oficial.bim11');
  const { id, codigo } = await registrarYEnviar(oficial, 'Intendencia', 'INT-004', 1);
  await cerrar(oficial);

  // Control positivo: la División de BIM-11 sí la ve en su bandeja.
  const propia = await iniciarSesion(browser, 'jlog.1de');
  await expect(propia.getByRole('link', { name: codigo, exact: true })).toBeVisible();
  await cerrar(propia);

  const ajena = await iniciarSesion(browser, 'jlog.2de');
  await expect(ajena.getByRole('link', { name: codigo, exact: true })).toHaveCount(0);
  await ajena.goto(`/solicitudes/${id}`);
  await expect(
    ajena.getByText('La solicitud no existe o no pertenece a su jurisdicción.'),
  ).toBeVisible();
  await cerrar(ajena);
});

test('una solicitud de material de guerra queda bloqueada por el COLOGE', async ({ browser }) => {
  const oficial = await iniciarSesion(browser, 'oficial.bim11');
  await oficial.goto('/solicitudes/nueva');
  await oficial.getByLabel('Categoría').selectOption({ label: 'Material de guerra' });
  const opcion = oficial.getByLabel('Ítem', { exact: true }).locator('option', { hasText: 'MG-001 —' });
  await expect(opcion).toHaveCount(1);
  await oficial.getByLabel('Ítem', { exact: true }).selectOption({ label: (await opcion.textContent())!.trim() });
  await oficial.getByLabel('Cantidad').fill('1');
  await oficial.getByRole('button', { name: 'Agregar ítem' }).click();
  await oficial.getByRole('button', { name: 'Enviar', exact: true }).click();

  // RN03: el material de guerra exige al COLOGE; el nivel no se omite: el envío se bloquea.
  await expect(oficial.getByText(/COLOGE.*La solicitud quedó Registrada\./)).toBeVisible();
  await expect(oficial.getByText(/Estado actual:/)).toContainText('Registrada');
  expect(new URL(oficial.url()).pathname).toBe('/solicitudes/nueva');
  await cerrar(oficial);
});
