// Apoyo de las pruebas del navegador (incremento 003, research §4).
// Cada usuario inicia sesión en un contexto nuevo del navegador: la sesión del SGA vive en
// sessionStorage, así que dos usuarios no comparten pestaña ni sesión.
import { expect, type Browser, type Page } from '@playwright/test';

export function contrasenaDemo(): string {
  const contrasena = process.env.CONTRASENA_DEMO;
  if (!contrasena) {
    throw new Error(
      'Falta CONTRASENA_DEMO: la contraseña de los usuarios de demostración (seeds, RC13).',
    );
  }
  return contrasena;
}

/** Pantalla inicial de cada usuario de prueba (006, research R8). */
function pantallaInicial(usuario: string): string {
  if (usuario.startsWith('almacenero.')) return 'Panel del almacén';
  if (usuario === 'admin') return 'Gestión de ítems';
  return 'Bandeja de solicitudes';
}

/** Abre un contexto nuevo, inicia sesión con el formulario y espera su pantalla inicial. */
export async function iniciarSesion(browser: Browser, usuario: string): Promise<Page> {
  const contexto = await browser.newContext();
  const pagina = await contexto.newPage();
  await pagina.goto('/ingresar');
  await pagina.getByLabel('Usuario').fill(usuario);
  await pagina.getByLabel('Contraseña').fill(contrasenaDemo());
  await pagina.getByRole('button', { name: 'Ingresar' }).click();
  await expect(pagina.getByRole('heading', { name: pantallaInicial(usuario) })).toBeVisible();
  return pagina;
}

/** Cierra el contexto del usuario (equivale a cerrar su pestaña). */
export async function cerrar(pagina: Page): Promise<void> {
  await pagina.context().close();
}

/** Estado visible en la ficha de la solicitud (etiqueta de la interfaz). */
export function fichaSolicitud(pagina: Page) {
  return pagina.locator('h2.ficha__titulo');
}

/**
 * Registra y envía una solicitud con un ítem desde "Nueva solicitud". Devuelve el id (de la
 * dirección del detalle) y el código.
 */
export async function registrarYEnviar(
  pagina: Page,
  categoria: 'Intendencia' | 'Material de guerra',
  itemCodigo: string,
  cantidad: number,
): Promise<{ id: string; codigo: string }> {
  await pagina.goto('/solicitudes/nueva');
  await expect(pagina.getByRole('heading', { name: 'Nueva solicitud' })).toBeVisible();
  await pagina.getByLabel('Categoría').selectOption({ label: categoria });
  const item = pagina.getByLabel('Ítem', { exact: true });
  const opcion = item.locator('option', { hasText: `${itemCodigo} —` });
  await expect(opcion).toHaveCount(1);
  await item.selectOption({ label: (await opcion.textContent())!.trim() });
  await pagina.getByLabel('Cantidad').fill(String(cantidad));
  await pagina.getByRole('button', { name: 'Agregar ítem' }).click();
  await pagina.getByRole('button', { name: 'Enviar', exact: true }).click();
  await pagina.waitForURL(/\/solicitudes\/[0-9a-f-]{36}$/);
  const id = new URL(pagina.url()).pathname.split('/').pop()!;
  const titulo = (await fichaSolicitud(pagina).textContent()) ?? '';
  const codigo = titulo.trim().split(/\s+/)[0];
  return { id, codigo };
}

/** Firma en el diálogo: confirmar está bloqueado hasta marcar "He revisado el documento". */
export async function firmarConRevision(pagina: Page, estadoSiguiente: string): Promise<void> {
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
