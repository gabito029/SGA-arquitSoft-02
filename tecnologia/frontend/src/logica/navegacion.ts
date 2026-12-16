// Menú de la cabecera según el rol (T102). El backend vuelve a validar cada acceso.
import type { Rol, Usuario } from '../api/tipos';

export interface OpcionMenu {
  ruta: string;
  etiqueta: string;
}

export const ROLES_ALMACEN: readonly Rol[] = ['JEFE_ALMACEN', 'ALMACENERO'];

export const RUTA_PANEL = '/panel-almacen';
export const RUTA_ITEMS = '/items';

/**
 * Pantalla inicial de cada rol (006, research R8): el almacenero va a su panel, el administrador
 * a la gestión de ítems y los demás a la bandeja, con su resumen arriba.
 */
export function inicioPorRol(rol: Rol | undefined): string {
  if (rol === 'ALMACENERO') return RUTA_PANEL;
  if (rol === 'ADMINISTRADOR') return RUTA_ITEMS;
  return '/bandeja';
}

export function menuPorRol(rol: Rol): OpcionMenu[] {
  // El administrador no ve solicitudes (006): su menú empieza por los ítems.
  if (rol === 'ADMINISTRADOR') {
    return [
      { ruta: RUTA_ITEMS, etiqueta: 'Ítems' },
      { ruta: '/verificar', etiqueta: 'Verificar PDF' },
    ];
  }
  // El almacenero tiene su panel como primera pestaña: es su pantalla inicial (HU14).
  const opciones: OpcionMenu[] =
    rol === 'ALMACENERO' ? [{ ruta: RUTA_PANEL, etiqueta: 'Panel' }] : [];
  opciones.push({ ruta: '/bandeja', etiqueta: 'Bandeja' });
  if (rol === 'OFICIAL_LOGISTICA') {
    opciones.push({ ruta: '/solicitudes/nueva', etiqueta: 'Nueva solicitud' });
  }
  if (ROLES_ALMACEN.includes(rol)) {
    opciones.push({ ruta: '/stock', etiqueta: 'Stock' });
  }
  // Todos los roles pueden verificar un PDF del SGA (002, US5); la API aplica la visibilidad.
  opciones.push({ ruta: '/verificar', etiqueta: 'Verificar PDF' });
  return opciones;
}

/**
 * Cómo se identifica al usuario en la cabecera, sin repetir el órgano: si el nombre ya lo
 * incluye ("Oficial de logística BIM-11"), no se agrega otra vez.
 */
export function identificacion(usuario: Usuario): string {
  const { nombre_completo: nombre, organo } = usuario;
  return nombre.includes(organo.codigo) ? nombre : `${nombre} · ${organo.codigo}`;
}
