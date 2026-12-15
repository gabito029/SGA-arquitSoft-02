// 006 (HU14): panel del almacenero.
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { PanelAlmacen } from '../../src/paginas/PanelAlmacen';
import { ITEM_INT_1, ITEM_INT_2 } from '../apoyo/catalogo';
import { respuesta, simularFetch } from '../apoyo/respuestas';

function renderizar() {
  return render(
    <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <PanelAlmacen />
    </MemoryRouter>,
  );
}

const PANEL = {
  almacen: { id: 'a1', codigo: 'SINTE', nombre: 'Almacén de Intendencia' },
  stock: [
    { item: ITEM_INT_1, cantidad: 4, umbral: 10, bajo_umbral: true },
    { item: ITEM_INT_2, cantidad: 10, umbral: 10, bajo_umbral: false },
  ],
  alertas: [{ item: ITEM_INT_1, cantidad: 4, umbral: 10 }],
  por_despachar: [
    {
      id: 'r1',
      codigo: 'REQ-2026-000012',
      unidad: 'BIM-11',
      monto_total: '1250.00',
      aprobada_en: '2026-12-15T10:00:00-05:00',
    },
  ],
  despachos_recientes: [
    {
      id: 'r0',
      codigo: 'REQ-2026-000010',
      unidad: 'BIM-12',
      despachado_en: '2026-12-15T09:00:00-05:00',
      despachado_por: 'Almacenero de Intendencia',
    },
  ],
};

describe('PanelAlmacen', () => {
  it('muestra alertas, por despachar, stock y despachos recientes', async () => {
    const fetchSimulado = simularFetch(respuesta(200, PANEL));
    renderizar();
    expect(await screen.findByText('Almacén de Intendencia')).toBeInTheDocument();
    expect(fetchSimulado.mock.calls[0][0]).toBe('/api/v1/reportes/panel-almacen');
    expect(screen.getByText(/INT-001 Ración de campaña: quedan/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'REQ-2026-000012' })).toHaveAttribute(
      'href',
      '/solicitudes/r1',
    );
    expect(screen.getByRole('cell', { name: '4 unidades' }).closest('tr')).toHaveClass(
      'fila--alerta',
    );
    expect(screen.getByRole('cell', { name: '10 unidades' }).closest('tr')).not.toHaveClass(
      'fila--alerta',
    );
    expect(screen.getByText(/Almacenero de Intendencia/)).toBeInTheDocument();
  });

  it('indica las secciones vacías', async () => {
    simularFetch(
      respuesta(200, {
        ...PANEL,
        alertas: [],
        por_despachar: [],
        despachos_recientes: [],
      }),
    );
    renderizar();
    expect(
      await screen.findByText('Ningún material está por debajo de su umbral.'),
    ).toBeInTheDocument();
    expect(
      screen.getByText('No hay solicitudes aprobadas esperando despacho.'),
    ).toBeInTheDocument();
    expect(screen.getByText('Todavía no hay despachos.')).toBeInTheDocument();
  });

  it('avisa si el almacenero no tiene almacén', async () => {
    simularFetch(
      respuesta(200, {
        almacen: null,
        stock: [],
        alertas: [],
        por_despachar: [],
        despachos_recientes: [],
      }),
    );
    renderizar();
    expect(await screen.findByText('Su usuario no tiene un almacén asignado.')).toBeInTheDocument();
  });

  it('muestra el error de la API', async () => {
    simularFetch(
      respuesta(403, {
        codigo: 'SIN_PERMISO',
        mensaje: 'Su rol no permite realizar esta acción.',
      }),
    );
    renderizar();
    expect(await screen.findByRole('alert')).toHaveTextContent('Su rol no permite');
  });

  it('Actualizar vuelve a pedir el panel (sin caché, DV-11)', async () => {
    const fetchSimulado = simularFetch(
      respuesta(200, PANEL),
      respuesta(200, { ...PANEL, alertas: [] }),
    );
    renderizar();
    expect(await screen.findByText('Alertas de stock')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /Actualizar/ }));
    expect(
      await screen.findByText('Ningún material está por debajo de su umbral.'),
    ).toBeInTheDocument();
    expect(fetchSimulado).toHaveBeenCalledTimes(2);
  });
});
