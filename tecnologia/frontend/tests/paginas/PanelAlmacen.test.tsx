// 006 (HU14): panel del almacenero.
import { render, screen, within } from '@testing-library/react';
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
  it('muestra los indicadores, el stock con críticos primero y las solicitudes', async () => {
    const fetchSimulado = simularFetch(respuesta(200, PANEL));
    renderizar();
    expect(await screen.findByText('Almacén de Intendencia')).toBeInTheDocument();
    expect(fetchSimulado.mock.calls[0][0]).toBe('/api/v1/reportes/panel-almacen');

    const indicadores = screen.getByRole('list', { name: 'Indicadores del almacén' });
    const tarjetas = within(indicadores).getAllByRole('listitem');
    expect(tarjetas.map((t) => t.querySelector('.kpi__valor')?.textContent)).toEqual([
      '2',
      '1',
      '1',
      '0',
    ]);
    expect(tarjetas[1]).toHaveClass('kpi--alerta');
    expect(tarjetas[1]).toHaveTextContent('Bajo umbral');
    expect(tarjetas[2]).toHaveClass('kpi--pendiente');
    expect(tarjetas[3]).toHaveTextContent('1 recientes en total');

    const stock = screen.getByRole('region', { name: 'Stock' });
    const filas = within(stock).getAllByRole('row').slice(1);
    // INT-002 llega primero en la respuesta, pero el crítico (INT-001) va arriba.
    expect(filas[0]).toHaveTextContent('INT-001');
    expect(filas[0]).toHaveClass('fila--alerta');
    expect(within(filas[0]).getByText('Stock bajo')).toBeInTheDocument();
    expect(filas[0].querySelector('.nivel__barra')).toHaveStyle({ width: '20%' });
    expect(filas[1]).toHaveTextContent('INT-002');
    expect(filas[1]).not.toHaveClass('fila--alerta');
    expect(within(filas[1]).queryByText('Stock bajo')).not.toBeInTheDocument();
    // Justo en el umbral: aviso visual "En el umbral" (no es stock bajo, RF09).
    expect(filas[1]).toHaveClass('fila--limite');
    expect(within(filas[1]).getByText('En el umbral')).toBeInTheDocument();

    // Aviso de stock bajo arriba, con los datos reales de las alertas.
    expect(screen.getByText('Stock bajo el umbral:').closest('.aviso-critico')).toHaveTextContent(
      'INT-001 Ración de campaña (quedan 4 unidades; umbral 10)',
    );
    const inventario = screen.getByRole('region', { name: 'Estado del inventario' });
    expect(inventario).toHaveTextContent('Óptimo0 ítems (0 %)');
    expect(inventario).toHaveTextContent('En el umbral1 ítem (50 %)');
    expect(inventario).toHaveTextContent('Bajo umbral1 ítem (50 %)');

    const porDespachar = screen.getByRole('region', { name: 'Por despachar' });
    expect(porDespachar).toHaveTextContent('REQ-2026-000012');
    expect(porDespachar).toHaveTextContent(/S\/\s1\s250,00/);
    expect(
      within(porDespachar).getByRole('link', { name: 'Ver detalle de REQ-2026-000012' }),
    ).toHaveAttribute('href', '/solicitudes/r1');

    const despachos = screen.getByRole('region', { name: 'Despachos recientes' });
    expect(within(despachos).getByRole('link', { name: 'REQ-2026-000010' })).toHaveAttribute(
      'href',
      '/solicitudes/r0',
    );
    expect(despachos).toHaveTextContent('Almacenero de Intendencia');
  });

  it('sin alertas ni pendientes, los indicadores no se marcan y las secciones lo dicen', async () => {
    simularFetch(
      respuesta(200, {
        ...PANEL,
        stock: [{ item: ITEM_INT_2, cantidad: 10, umbral: 10, bajo_umbral: false }],
        alertas: [],
        por_despachar: [],
        despachos_recientes: [],
      }),
    );
    renderizar();
    expect(
      await screen.findByText('No hay solicitudes aprobadas esperando despacho.'),
    ).toBeInTheDocument();
    expect(screen.getByText('Todavía no hay despachos.')).toBeInTheDocument();
    expect(screen.getByText('ningún material en alerta')).toBeInTheDocument();
    expect(document.querySelector('.aviso-critico')).toBeNull();
    expect(screen.getByRole('region', { name: 'Estado del inventario' })).toHaveTextContent(
      'En el umbral1 ítem (100 %)',
    );
    const tarjetas = within(
      screen.getByRole('list', { name: 'Indicadores del almacén' }),
    ).getAllByRole('listitem');
    expect(tarjetas[1]).toHaveClass('kpi--correcto');
    expect(tarjetas[2]).toHaveClass('kpi--neutral');
  });

  it('una solicitud aprobada sin monto ni fecha muestra guiones', async () => {
    simularFetch(
      respuesta(200, {
        ...PANEL,
        por_despachar: [{ ...PANEL.por_despachar[0], monto_total: null, aprobada_en: null }],
      }),
    );
    renderizar();
    const porDespachar = await screen.findByRole('region', { name: 'Por despachar' });
    expect(porDespachar.querySelector('.pendientes__monto')).toHaveTextContent('—');
    expect(porDespachar).toHaveTextContent('Unidad BIM-11 · Aprobada —');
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
      respuesta(200, {
        ...PANEL,
        stock: PANEL.stock.map((l) => ({ ...l, bajo_umbral: false })),
        alertas: [],
      }),
    );
    renderizar();
    expect(await screen.findByText('Stock bajo')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /Actualizar/ }));
    expect(await screen.findByText('ningún material en alerta')).toBeInTheDocument();
    expect(fetchSimulado).toHaveBeenCalledTimes(2);
  });
});
