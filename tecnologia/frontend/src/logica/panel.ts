// Cálculos del panel del almacenero (006, HU14): orden del stock, nivel de la barra y despachos
// del día. Solo presentación: "bajo umbral" lo decide el backend (RF09: por debajo del umbral).
import type { LineaStockPanel } from '../api/reportes';

/**
 * Críticos primero: los que están bajo el umbral y, dentro de cada grupo, los que tienen menos
 * stock en proporción a su umbral. A igual proporción, por código.
 */
export function ordenarStock(stock: readonly LineaStockPanel[]): LineaStockPanel[] {
  const proporcion = (s: LineaStockPanel) =>
    s.umbral > 0 ? s.cantidad / s.umbral : Number.POSITIVE_INFINITY;
  return [...stock].sort(
    (a, b) =>
      Number(b.bajo_umbral) - Number(a.bajo_umbral) ||
      proporcion(a) - proporcion(b) ||
      a.item.codigo.localeCompare(b.item.codigo),
  );
}

/**
 * Ancho de la barra de nivel, de 0 a 100. La escala llega al doble del umbral, así que la marca
 * del umbral queda siempre al medio de la barra. Sin umbral, la barra va llena si hay stock.
 */
export function nivelStock(cantidad: number, umbral: number): number {
  if (umbral <= 0) return cantidad > 0 ? 100 : 0;
  return Math.max(0, Math.min(100, Math.round((cantidad / (umbral * 2)) * 100)));
}

/** Despachos de la lista cuya fecha local es la de hoy. */
export function despachosDeHoy(
  despachos: readonly { despachado_en: string }[],
  ahora: Date = new Date(),
): number {
  return despachos.filter((d) => {
    const fecha = new Date(d.despachado_en);
    return (
      fecha.getFullYear() === ahora.getFullYear() &&
      fecha.getMonth() === ahora.getMonth() &&
      fecha.getDate() === ahora.getDate()
    );
  }).length;
}

export type NivelStock = 'bajo' | 'limite' | 'optimo';

/**
 * Nivel visual de una línea: "bajo" lo decide el backend (RF09: por debajo del umbral); "límite"
 * es solo un aviso visual cuando la cantidad es justo el umbral; el resto, "óptimo".
 */
export function nivelDe(s: LineaStockPanel): NivelStock {
  if (s.bajo_umbral) return 'bajo';
  if (s.umbral > 0 && s.cantidad <= s.umbral) return 'limite';
  return 'optimo';
}

/** Cuántas líneas hay en cada nivel, para la distribución del inventario. */
export function distribucionNiveles(stock: readonly LineaStockPanel[]): Record<NivelStock, number> {
  const cuenta: Record<NivelStock, number> = { bajo: 0, limite: 0, optimo: 0 };
  for (const s of stock) cuenta[nivelDe(s)] += 1;
  return cuenta;
}
