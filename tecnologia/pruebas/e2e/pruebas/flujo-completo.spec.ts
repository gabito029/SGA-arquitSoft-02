// Flujo completo en el navegador (spec 003, US1 escenarios 1–4; FR-001, FR-003).
// Registro → visto bueno → conformidad → aprobación (con la revisión del documento) → despacho →
// acta con diferencia → PDF auténtico y alterado. Usa solo las pantallas de la aplicación.
import { readFile } from 'node:fs/promises';
import { expect, test, type Page } from '@playwright/test';
import { cerrar, fichaSolicitud, iniciarSesion, registrarYEnviar } from '../apoyo/sesion';

test.describe.configure({ mode: 'serial' });

let solicitud: { id: string; codigo: string };
let rutaPdf: string;

async function abrirSolicitud(pagina: Page) {
  await pagina.goto(`/solicitudes/${solicitud.id}`);
  await expect(fichaSolicitud(pagina)).toContainText(solicitud.codigo);
}

/** Firma en el diálogo: confirmar está bloqueado hasta marcar "He revisado el documento". */
async function firmarConRevision(pagina: Page, estadoSiguiente: string) {
  await pagina.getByRole('button', { name: 'Firmar', exact: true }).click();
  const dialogo = pagina.getByRole('alertdialog', { name: /Firmar la solicitud/ });
  await expect(dialogo).toBeVisible();
  const confirmar = dialogo.getByRole('button', { name: 'Sí, firmar' });
  await expect(confirmar).toBeDisabled();
  // La casilla aparece cuando el documento a revisar ya cargó dentro del diálogo.
  await expect(dialogo.getByLabel('Documento a revisar')).toBeVisible();
  await dialogo.getByLabel('He revisado el documento').check();
  await expect(confirmar).toBeEnabled();
  await confirmar.click();
  await expect(fichaSolicitud(pagina)).toContainText(estadoSiguiente);
}

test('el oficial de BIM-11 registra y envía una solicitud de intendencia', async ({ browser }) => {
  const oficial = await iniciarSesion(browser, 'oficial.bim11');
  solicitud = await registrarYEnviar(oficial, 'Intendencia', 'INT-001', 2);
  await expect(fichaSolicitud(oficial)).toContainText('En visto bueno de la unidad');
  await cerrar(oficial);
});

test('comandante, División y jefe de almacén firman tras revisar el documento', async ({
  browser,
}) => {
  const pasos: [string, string][] = [
    ['cmdte.bim11', 'En conformidad de la División/Brigada'],
    ['jlog.1de', 'En aprobación del almacén'],
    ['jalm.sinte', 'Aprobada'],
  ];
  for (const [usuario, estadoSiguiente] of pasos) {
    const pagina = await iniciarSesion(browser, usuario);
    await abrirSolicitud(pagina);
    await firmarConRevision(pagina, estadoSiguiente);
    if (usuario === 'jalm.sinte') {
      await pagina.getByRole('button', { name: 'Ver documento', exact: true }).click();
      const documento = pagina.getByRole('article', { name: /Documento oficial/ });
      await expect(documento.locator('.sello')).toHaveCount(3);
    }
    await cerrar(pagina);
  }
});

test('el almacenero despacha lo aprobado', async ({ browser }) => {
  const almacenero = await iniciarSesion(browser, 'almacenero.sinte');
  await abrirSolicitud(almacenero);
  await almacenero.getByLabel(/^INT-001 — .*solicitado/).fill('2');
  await almacenero.getByRole('button', { name: 'Confirmar despacho' }).click();
  await almacenero
    .getByRole('alertdialog', { name: /Despachar estas cantidades/ })
    .getByRole('button', { name: 'Sí, despachar' })
    .click();
  await expect(fichaSolicitud(almacenero)).toContainText('Despachada');
  await cerrar(almacenero);
});

test('el oficial firma el acta con una diferencia y descarga el PDF', async ({ browser }) => {
  const oficial = await iniciarSesion(browser, 'oficial.bim11');
  await abrirSolicitud(oficial);
  await oficial.getByLabel(/^INT-001 — recibido/).fill('1');
  await oficial.getByLabel('INT-001 — observación').fill('Llegó una ración dañada (prueba E2E)');
  await expect(oficial.getByText('1 ítem(s) con diferencias.')).toBeVisible();
  await oficial.getByRole('button', { name: 'Firmar acta', exact: true }).click();
  await oficial
    .getByRole('alertdialog', { name: /Firmar el acta de recepción/ })
    .getByRole('button', { name: 'Sí, firmar el acta' })
    .click();
  await expect(fichaSolicitud(oficial)).toContainText('Recibida');
  await expect(oficial.getByText(/Recibido: 1/)).toBeVisible();
  await expect(oficial.getByText(/Observación: Llegó una ración dañada/)).toBeVisible();

  await oficial.getByRole('button', { name: 'Ver documento del acta' }).click();
  const acta = oficial.getByRole('article', { name: /Documento oficial/ }).last();
  await expect(acta.locator('.sello')).toHaveCount(1);

  const descarga = oficial.waitForEvent('download');
  await oficial.getByRole('button', { name: 'Descargar PDF', exact: true }).click();
  const archivo = await descarga;
  expect(archivo.suggestedFilename()).toBe(`${solicitud.codigo}.pdf`);
  rutaPdf = test.info().outputPath(archivo.suggestedFilename());
  await archivo.saveAs(rutaPdf);
  await cerrar(oficial);
});

test('el PDF descargado es AUTÉNTICO y una copia con un byte cambiado es ALTERADO', async ({
  browser,
}) => {
  const original = await readFile(rutaPdf);
  const alterado = Buffer.from(original);
  const medio = Math.floor(alterado.length / 2);
  alterado[medio] = alterado[medio] ^ 0x01;

  const auditor = await iniciarSesion(browser, 'oficial.bim11');
  await auditor.goto('/verificar');
  const resultado = auditor.locator('#titulo-resultado');

  await auditor.getByLabel(/Archivo PDF/).setInputFiles(rutaPdf);
  await auditor.getByRole('button', { name: 'Verificar', exact: true }).click();
  await expect(resultado).toHaveText('Auténtico');

  await auditor.getByLabel(/Archivo PDF/).setInputFiles({
    name: `${solicitud.codigo}-alterado.pdf`,
    mimeType: 'application/pdf',
    buffer: alterado,
  });
  await auditor.getByRole('button', { name: 'Verificar', exact: true }).click();
  await expect(resultado).toHaveText('Alterado');
  await cerrar(auditor);
});
