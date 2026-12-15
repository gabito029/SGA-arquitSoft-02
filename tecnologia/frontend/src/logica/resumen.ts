// Tarjetas del resumen personal (006, HU15; research R8): tocar una tarjeta filtra la bandeja.
// "Esperan mi firma" filtra por el estado del nivel del usuario; "Total que veo" quita el filtro.
// "Firmadas" y "Rechazadas por mí" son informativas: la bandeja no filtra por historial.
import type { EstadoRequerimiento } from '../api/tipos';
import { RUTA_BANDEJA } from './retorno';

export const PARAMETRO_ESTADO = 'estado';

/** Enlace de la bandeja con el filtro de estado (o sin filtro si no hay estado). */
export function enlaceBandeja(estado: string | null | undefined): string {
  return estado
    ? `${RUTA_BANDEJA}?${PARAMETRO_ESTADO}=${encodeURIComponent(estado)}`
    : RUTA_BANDEJA;
}

/** Lee el filtro de la URL; solo acepta un estado de los que el usuario puede filtrar. */
export function estadoDeLaUrl(
  valor: string | null,
  permitidos: readonly EstadoRequerimiento[],
): EstadoRequerimiento | '' {
  return valor && (permitidos as readonly string[]).includes(valor)
    ? (valor as EstadoRequerimiento)
    : '';
}
