// Gestión de ítems del administrador (incremento 006, HU11/RF10; contracts/api.md).
import { api } from './cliente';
import type { Categoria, Item } from './tipos';

const RUTA = '/catalogo/items';

export interface ItemNuevo {
  codigo: string;
  nombre: string;
  categoria: Categoria;
  unidad_medida: string;
  /** Decimal como texto, p. ej. "95.00". */
  valor_unitario: string;
}

/** Solo los campos editables: el código y la categoría no cambian. */
export type CambiosItem = Partial<Pick<ItemNuevo, 'nombre' | 'unidad_medida' | 'valor_unitario'>>;

/** Todos los ítems, también los desactivados (la API lo permite solo al administrador). */
export function listarTodosLosItems(): Promise<Item[]> {
  return api.get<Item[]>(RUTA, { incluir_inactivos: 'true' });
}

export function registrarItem(datos: ItemNuevo): Promise<Item> {
  return api.post<Item>(RUTA, datos);
}

export function editarItem(id: string, cambios: CambiosItem): Promise<Item> {
  return api.patch<Item>(`${RUTA}/${id}`, cambios);
}

export function desactivarItem(id: string): Promise<Item> {
  return api.post<Item>(`${RUTA}/${id}/desactivar`);
}
