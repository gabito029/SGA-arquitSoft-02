// Panel del almacenero (GET /api/v1/reportes/panel-almacen; incremento 006, HU14).
import { api } from './cliente';

export interface ItemPanel {
  id: string;
  codigo: string;
  nombre: string;
  unidad_medida: string;
}

export interface LineaStockPanel {
  item: ItemPanel;
  cantidad: number;
  umbral: number;
  bajo_umbral: boolean;
}

export interface PanelAlmacenDatos {
  almacen: { id: string; codigo: string; nombre: string } | null;
  stock: LineaStockPanel[];
  alertas: { item: ItemPanel; cantidad: number; umbral: number }[];
  por_despachar: {
    id: string;
    codigo: string;
    unidad: string;
    monto_total: string | null;
    aprobada_en: string | null;
  }[];
  despachos_recientes: {
    id: string;
    codigo: string;
    unidad: string;
    despachado_en: string;
    despachado_por: string;
  }[];
}

export function panelAlmacen(): Promise<PanelAlmacenDatos> {
  return api.get<PanelAlmacenDatos>('/reportes/panel-almacen');
}

// Resumen de mis solicitudes (GET /api/v1/reportes/resumen; incremento 006, HU15).
export interface ResumenSolicitudes {
  estado_de_mi_nivel: string | null;
  esperan_mi_firma: number;
  respondidas: number;
  firmadas: number;
  rechazadas: number;
  totales_por_estado: Record<string, number>;
  total: number;
}

export function resumenSolicitudes(): Promise<ResumenSolicitudes> {
  return api.get<ResumenSolicitudes>('/reportes/resumen');
}
