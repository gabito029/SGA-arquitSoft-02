// Aislamiento entre Divisiones (spec 003, US1 escenario 5; FR-002). El escenario 6 (bloqueo del
// COLOGE) lo reemplaza reglas-aprobacion.spec.ts (005).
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
