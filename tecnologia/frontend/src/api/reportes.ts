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
