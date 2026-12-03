// Biblioteca de apoyo de las pruebas Jest + Supertest contra la API del SGA (por HTTP).
// La contraseña de los usuarios de demostración llega por CONTRASENA_DEMO (nunca en el código).
import request from 'supertest';

export const BASE_URL = process.env.API_URL ?? 'http://localhost:8080';
export const API = '/api/v1';

/** Cliente Supertest sobre el sistema levantado (Nginx → API). */
export const http = () => request(BASE_URL);

export function contrasenaDemo(): string {
  const valor = process.env.CONTRASENA_DEMO;
  if (!valor) {
    throw new Error('Falta CONTRASENA_DEMO: la contraseña de los usuarios de demostración.');
  }
  return valor;
}

const tokens = new Map<string, string>();

/** Inicia sesión (una vez por usuario) y devuelve la cabecera Authorization. */
export async function cabeceras(usuario: string): Promise<{ Authorization: string }> {
  let token = tokens.get(usuario);
  if (!token) {
    const respuesta = await http()
      .post(`${API}/auth/login`)
      .send({ usuario, contrasena: contrasenaDemo() });
    if (respuesta.status !== 200) {
      throw new Error(`No se pudo iniciar sesión como ${usuario}: ${respuesta.status}`);
    }
    token = respuesta.body.access_token as string;
    tokens.set(usuario, token);
  }
  return { Authorization: `Bearer ${token}` };
}

type Categoria = 'INTENDENCIA' | 'MATERIAL_GUERRA';
const catalogo = new Map<string, string>();

/** Id de un ítem del catálogo por su código (INT-001, MG-001…). */
export async function itemId(codigo: string): Promise<string> {
  if (catalogo.size === 0) {
    const auth = await cabeceras('oficial.bim11');
    for (const categoria of ['INTENDENCIA', 'MATERIAL_GUERRA'] as Categoria[]) {
      const respuesta = await http().get(`${API}/catalogo/items`).query({ categoria }).set(auth);
      for (const item of respuesta.body as { id: string; codigo: string }[]) {
        catalogo.set(item.codigo, item.id);
      }
    }
  }
  const id = catalogo.get(codigo);
  if (!id) throw new Error(`El ítem ${codigo} no está en el catálogo activo`);
  return id;
}

export async function cuerpo(...lineas: [string, number][]) {
  return { items: await Promise.all(lineas.map(async ([c, n]) => ({ item_id: await itemId(c), cantidad: n }))) };
}

/** Registra una solicitud en BORRADOR y devuelve su id. */
export async function registrar(lineas: [string, number][], oficial = 'oficial.bim11'): Promise<string> {
  const respuesta = await http()
    .post(`${API}/requerimientos`)
    .set(await cabeceras(oficial))
    .send(await cuerpo(...lineas));
  if (respuesta.status !== 201) throw new Error(`Registro: ${respuesta.status} ${respuesta.text}`);
  return respuesta.body.id as string;
}

export async function enviar(id: string, oficial = 'oficial.bim11') {
  return http().post(`${API}/requerimientos/${id}/enviar`).set(await cabeceras(oficial));
}

export async function registrarYEnviar(lineas: [string, number][]): Promise<string> {
  const id = await registrar(lineas);
  const respuesta = await enviar(id);
  if (respuesta.status !== 200) throw new Error(`Envío: ${respuesta.status} ${respuesta.text}`);
  return id;
}

/** Firma APROBAR; ``revision`` = 'omitir' envía la firma sin el campo documento_revisado. */
export async function firmar(id: string, usuario: string, revision: boolean | 'omitir' = true) {
  const datos: Record<string, unknown> = { decision: 'APROBAR' };
  if (revision !== 'omitir') datos.documento_revisado = revision;
  return http().post(`${API}/requerimientos/${id}/firmas`).set(await cabeceras(usuario)).send(datos);
}

/** Firmantes del conducto regular de una solicitud de intendencia de BIM-11. */
export const CONDUCTO_BIM11 = ['cmdte.bim11', 'jlog.1de', 'jalm.sinte'] as const;

/** Con monto bajo queda APROBADA con la conformidad (RN04) y el jefe de almacén no firma. */
export async function aprobada(lineas: [string, number][]): Promise<string> {
  const id = await registrarYEnviar(lineas);
  for (const usuario of CONDUCTO_BIM11) {
    const respuesta = await firmar(id, usuario);
    if (respuesta.status !== 201) throw new Error(`Firma de ${usuario}: ${respuesta.status} ${respuesta.text}`);
    if (respuesta.body.estado === 'APROBADA') break;
  }
  return id;
}

export async function despachar(id: string, lineas: [string, number][], usuario = 'almacenero.sinte') {
  return http()
    .post(`${API}/requerimientos/${id}/despacho`)
    .set(await cabeceras(usuario))
    .send(await cuerpo(...lineas));
}

/** Stock actual de un ítem en el almacén de Intendencia (lo ve el almacenero). */
export async function stock(codigo: string): Promise<number> {
  const respuesta = await http()
    .get(`${API}/inventario/stock`)
    .query({ size: 50 })  // máximo de la API
    .set(await cabeceras('almacenero.sinte'));
  const fila = (respuesta.body.items as { item: { codigo: string }; cantidad: number }[]).find(
    (s) => s.item.codigo === codigo,
  );
  if (!fila) throw new Error(`Sin stock registrado de ${codigo}`);
  return fila.cantidad;
}
