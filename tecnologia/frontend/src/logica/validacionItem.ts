// Validación del formulario de ítems (006; data-model.md §4 Ítem.codigo, Ítem.nombre,
// Ítem.unidad_medida, Ítem.valor_unitario). La API vuelve a validar todo; esto solo da respuesta
// inmediata y usa las mismas reglas y mensajes.

export interface FormularioItem {
  codigo: string;
  nombre: string;
  unidad_medida: string;
  valor_unitario: string;
}

export type ErroresItem = Partial<Record<keyof FormularioItem, string>>;

export const MENSAJES_ITEM = {
  codigo: 'Use de 3 a 20 caracteres: mayúsculas, números y guiones (por ejemplo, INT-011).',
  nombre: 'El nombre debe tener entre 3 y 120 caracteres.',
  unidad_medida: 'La unidad de medida debe tener entre 1 y 20 caracteres.',
  valor_unitario: 'El valor debe ser mayor o igual que 0, con 2 decimales como máximo.',
} as const;

const PATRON_CODIGO = /^[A-Z0-9-]{3,20}$/;
const PATRON_VALOR = /^\d+([.,]\d{1,2})?$/;

/** Código en mayúsculas y sin espacios alrededor, como lo guarda la API. */
export function normalizarCodigo(codigo: string): string {
  return codigo.trim().toUpperCase();
}

/** "95,5" → "95.50"; null si no es un valor válido. */
export function normalizarValor(valor: string): string | null {
  const texto = valor.trim();
  if (!PATRON_VALOR.test(texto)) return null;
  return Number(texto.replace(',', '.')).toFixed(2);
}

function longitud(texto: string, minimo: number, maximo: number): boolean {
  const n = texto.trim().length;
  return n >= minimo && n <= maximo;
}

/** Errores por campo; con `soloEditables`, no revisa el código (no se edita). */
export function validarItem(datos: FormularioItem, soloEditables = false): ErroresItem {
  const errores: ErroresItem = {};
  if (!soloEditables && !PATRON_CODIGO.test(normalizarCodigo(datos.codigo))) {
    errores.codigo = MENSAJES_ITEM.codigo;
  }
  if (!longitud(datos.nombre, 3, 120)) errores.nombre = MENSAJES_ITEM.nombre;
  if (!longitud(datos.unidad_medida, 1, 20)) errores.unidad_medida = MENSAJES_ITEM.unidad_medida;
  if (normalizarValor(datos.valor_unitario) === null) {
    errores.valor_unitario = MENSAJES_ITEM.valor_unitario;
  }
  return errores;
}
