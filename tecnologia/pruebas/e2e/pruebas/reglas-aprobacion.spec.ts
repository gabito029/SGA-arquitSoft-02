// Los dos casos del incremento 005 en el navegador: autorización del COLOGE (HU04) y aprobación
// automática de bajo riesgo (HU06).
import { expect, test, type Browser } from '@playwright/test';
import {
  cerrar,
  fichaSolicitud,
  firmarConRevision,
  iniciarSesion,
  registrarYEnviar,
} from '../apoyo/sesion';

async function firmarComo(browser: Browser, usuario: string, id: string, siguiente: string) {
  const pagina = await iniciarSesion(browser, usuario);
  await pagina.goto(`/solicitudes/${id}`);
  await firmarConRevision(pagina, siguiente);
  return pagina;
}

test('el material de guerra pasa por el COLOGE y su sello queda en el documento', async ({
  browser,
}) => {
  const oficial = await iniciarSesion(browser, 'oficial.bim11');
  const { id, codigo } = await registrarYEnviar(oficial, 'Material de guerra', 'MG-001', 1);
  await cerrar(oficial);

  await cerrar(await firmarComo(browser, 'cmdte.bim11', id, 'En conformidad de la División/Brigada'));
  await cerrar(await firmarComo(browser, 'jlog.1de', id, 'En autorización del COLOGE'));

  const cologe = await iniciarSesion(browser, 'jlog.cologe');
  await expect(cologe.getByRole('link', { name: codigo, exact: true })).toBeVisible();
  await cologe.goto(`/solicitudes/${id}`);
  await expect(cologe.getByRole('button', { name: 'Rechazar', exact: true })).toBeVisible();
  await firmarConRevision(cologe, 'En aprobación del almacén');
  await cologe.getByRole('button', { name: 'Ver documento', exact: true }).click();
  const documento = cologe.getByRole('article', { name: /Documento oficial/ });
  await expect(documento.locator('.sello')).toHaveCount(3);
  await expect(documento.locator('.sello').last()).toContainText('Autorización del COLOGE');
  await cerrar(cologe);

  await cerrar(await firmarComo(browser, 'jalm.smge', id, 'Aprobada'));
});

test('la intendencia de monto bajo se aprueba automáticamente, sin firma del almacén', async ({
  browser,
}) => {
  const oficial = await iniciarSesion(browser, 'oficial.bim11');
  const { id } = await registrarYEnviar(oficial, 'Intendencia', 'INT-001', 1);
  await cerrar(oficial);

  await cerrar(await firmarComo(browser, 'cmdte.bim11', id, 'En conformidad de la División/Brigada'));
  const division = await firmarComo(browser, 'jlog.1de', id, 'Aprobada');
  await division.getByRole('button', { name: 'Ver línea de tiempo' }).click();
  await expect(division.getByText('Aprobación automática por regla', { exact: true })).toBeVisible();
  await expect(division.getByText(/Sin firma de persona\. La activó/)).toBeVisible();
  await division.getByRole('button', { name: 'Ver documento', exact: true }).click();
  const documento = division.getByRole('article', { name: /Documento oficial/ });
  await expect(documento.locator('.sello')).toHaveCount(2);
  await cerrar(division);

  const almacen = await iniciarSesion(browser, 'jalm.sinte');
  await almacen.goto(`/solicitudes/${id}`);
  await expect(fichaSolicitud(almacen)).toContainText('Aprobada');
  await expect(almacen.getByRole('button', { name: 'Firmar', exact: true })).toHaveCount(0);
  await cerrar(almacen);
});
