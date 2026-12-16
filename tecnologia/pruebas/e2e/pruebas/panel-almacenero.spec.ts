// Panel del almacenero en el navegador (006, US1; HU14/RF13): al ingresar ve su panel; una
// solicitud aprobada aparece en "Por despachar" y, tras despacharla y pulsar Actualizar, en
// "Despachos recientes". Usa solo las pantallas de la aplicación.
import { expect, test } from '@playwright/test';
import {
  cerrar,
  fichaSolicitud,
  firmarConRevision,
  iniciarSesion,
  registrarYEnviar,
} from '../apoyo/sesion';

test('el almacenero ve lo aprobado en su panel, lo despacha y lo ve en sus despachos', async ({
  browser,
}) => {
  // S/ 35.50: bajo riesgo, queda aprobada con la conformidad de la División (RN04).
  const oficial = await iniciarSesion(browser, 'oficial.bim11');
  const { codigo } = await registrarYEnviar(oficial, 'Intendencia', 'INT-001', 1);
  await cerrar(oficial);
  for (const [usuario, estado] of [
    ['cmdte.bim11', 'En conformidad de la División/Brigada'],
    ['jlog.1de', 'Aprobada'],
  ] as const) {
    const firmante = await iniciarSesion(browser, usuario);
    await firmante.getByRole('link', { name: codigo, exact: true }).click();
    await firmarConRevision(firmante, estado);
    await cerrar(firmante);
  }

  const almacenero = await iniciarSesion(browser, 'almacenero.sinte');
  // Su pantalla inicial es el panel, con PANEL como primera pestaña marcada como activa.
  const menu = almacenero.getByRole('navigation', { name: 'Menú principal' });
  await expect(menu.getByRole('link').first()).toHaveText('Panel');
  await expect(menu.getByRole('link', { name: 'Panel' })).toHaveAttribute('aria-current', 'page');
  await expect(almacenero.getByRole('list', { name: 'Indicadores del almacén' })).toBeVisible();
  await expect(almacenero.getByRole('region', { name: 'Stock' })).toBeVisible();
  const porDespachar = almacenero.getByRole('region', { name: 'Por despachar' });
  await porDespachar.getByRole('link', { name: `Ver detalle de ${codigo}`, exact: true }).click();
  await expect(fichaSolicitud(almacenero)).toContainText(codigo);
  await almacenero.getByLabel(/^INT-001 — .*solicitado/).fill('1');
  await almacenero.getByRole('button', { name: 'Confirmar despacho' }).click();
  await almacenero
    .getByRole('alertdialog')
    .getByRole('button', { name: /Sí, despachar/ })
    .click();
  await expect(fichaSolicitud(almacenero)).toContainText('Despachada');

  await menu.getByRole('link', { name: 'Panel' }).click();
  await almacenero.getByRole('button', { name: 'Actualizar' }).click();
  const despachos = almacenero.getByRole('region', { name: 'Despachos recientes' });
  await expect(despachos.getByRole('link', { name: codigo, exact: true })).toBeVisible();
  await expect(
    almacenero
      .getByRole('region', { name: 'Por despachar' })
      .getByRole('link', { name: `Ver detalle de ${codigo}` }),
  ).toHaveCount(0);
  await cerrar(almacenero);
});
