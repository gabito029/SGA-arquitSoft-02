// T063: bandeja paginada con filtro por estado, carga y lista vacía.
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { fijarToken } from '../../src/api/cliente';
import { SesionProveedor } from '../../src/auth/SesionContexto';
import { Bandeja } from '../../src/paginas/Bandeja';
import { requerimiento } from '../apoyo/catalogo';
import { respuesta, simularFetch, token } from '../apoyo/respuestas';

function renderizar() {
  sessionStorage.setItem('sga.sesion', JSON.stringify(token()));
  return render(
    <SesionProveedor>
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <Bandeja />
      </MemoryRouter>
    </SesionProveedor>,
  );
}

afterEach(() => {
  sessionStorage.clear();
  fijarToken(null);
});

describe('Bandeja', () => {
  it('muestra una tabla con encabezados, fecha y la acción pendiente (T101)', async () => {
    simularFetch(
      respuesta(200, {
        items: [
          requerimiento({
            estado: 'PENDIENTE_VB_UNIDAD',
            acciones_disponibles: ['FIRMAR', 'RECHAZAR'],
            creado_en: '2026-11-23T10:00:00',
          }),
          requerimiento({ id: 'otra', codigo: 'REQ-2026-000002', acciones_disponibles: [] }),
        ],
        total: 2,
        page: 1,
        size: 20,
        totales_por_estado: {},
      }),
    );
    renderizar();
    const tabla = await screen.findByRole('table');
    const encabezados = within(tabla)
      .getAllByRole('columnheader')
      .map((c) => c.textContent);
    expect(encabezados).toEqual([
      'Código',
      'Categoría',
      'Unidad',
      'Fecha',
      'Estado',
      'Acción pendiente',
    ]);
    const [, primera, segunda] = within(tabla).getAllByRole('row');
    expect(within(primera).getByRole('link', { name: 'REQ-2026-000001' })).toBeInTheDocument();
    expect(primera).toHaveTextContent('Intendencia');
    expect(primera).toHaveTextContent('23/11/2026');
    expect(primera).toHaveTextContent('En visto bueno de la unidad');
    expect(within(primera).getByText('Por firmar')).toHaveClass('pendiente');
    expect(segunda).toHaveTextContent('—');
    // En celular cada celda lleva su etiqueta (se muestra con CSS).
    expect(within(primera).getAllByRole('cell')[3]).toHaveAttribute('data-etiqueta', 'Fecha');
  });

  it('resume los totales de todas las solicitudes visibles, no los de la página (FR-020)', async () => {
    const totales_por_estado = {
      BORRADOR: 30,
      PENDIENTE_VB_UNIDAD: 4,
      PENDIENTE_APROBACION: 3,
      CONFIRMADA: 2,
      ANULADA: 1,
    };
    const fetchSimulado = simularFetch(
      respuesta(200, {
        items: [requerimiento({ estado: 'BORRADOR' })],
        total: 40,
        page: 1,
        size: 20,
        totales_por_estado,
      }),
      respuesta(200, { items: [], total: 0, page: 1, size: 20, totales_por_estado }),
    );
    renderizar();
    const tarjetas = () =>
      within(screen.getByRole('region', { name: 'Resumen por estado' }))
        .getAllByRole('listitem')
        .map((t) => t.textContent);
    const esperadas = ['30Registradas', '7En trámite', '2Recibidas', '1Rechazadas o anuladas'];
    expect(
      await screen.findByText('Totales de todas las solicitudes que puede ver'),
    ).toBeInTheDocument();
    expect(tarjetas()).toEqual(esperadas);
    // Los totales llegan con la bandeja: no hay llamadas nuevas a la API.
    expect(fetchSimulado).toHaveBeenCalledTimes(1);

    // Con un filtro sin resultados, el resumen sigue mostrando todas.
    await userEvent.setup().selectOptions(screen.getByLabelText('Estado'), 'APROBADA');
    expect(await screen.findByText('No hay solicitudes en este estado.')).toBeInTheDocument();
    expect(tarjetas()).toEqual(esperadas);
  });

  it('muestra el estado de lista vacía', async () => {
    simularFetch(respuesta(200, { items: [], total: 0, page: 1, size: 20, totales_por_estado: {} }));
    renderizar();
    expect(await screen.findByText('No hay solicitudes para mostrar.')).toBeInTheDocument();
    expect(screen.queryByRole('region', { name: 'Resumen por estado' })).not.toBeInTheDocument();
  });

  it('filtra por estado y vuelve a la primera página', async () => {
    const vacia = { items: [], total: 0, page: 1, size: 20, totales_por_estado: {} };
    const fetchSimulado = simularFetch(respuesta(200, vacia), respuesta(200, vacia));
    renderizar();
    await screen.findByText('No hay solicitudes para mostrar.');
    await userEvent.setup().selectOptions(screen.getByLabelText('Estado'), 'PENDIENTE_VB_UNIDAD');

    await waitFor(() => expect(fetchSimulado).toHaveBeenCalledTimes(2));
    expect(fetchSimulado.mock.calls[1][0]).toBe(
      '/api/v1/requerimientos?page=1&size=20&estado=PENDIENTE_VB_UNIDAD',
    );
    expect(await screen.findByText('No hay solicitudes en este estado.')).toBeInTheDocument();
  });

  it('pagina cuando hay más de una página', async () => {
    const items = [requerimiento()];
    const fetchSimulado = simularFetch(
      respuesta(200, { items, total: 25, page: 1, size: 20, totales_por_estado: {} }),
      respuesta(200, { items, total: 25, page: 2, size: 20, totales_por_estado: {} }),
    );
    renderizar();
    const usuario = userEvent.setup();
    await usuario.click(await screen.findByRole('button', { name: 'Siguiente' }));
    expect(await screen.findByText('Página 2 de 2')).toBeInTheDocument();
    expect(fetchSimulado.mock.calls[1][0]).toBe('/api/v1/requerimientos?page=2&size=20');
  });

  it('muestra el error de la API en español', async () => {
    simularFetch(new TypeError('sin red'));
    renderizar();
    expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo conectar con el servidor');
  });

  it('toma el filtro de la URL, como lo dejan las tarjetas de Mi resumen (006)', async () => {
    const fetchSimulado = simularFetch(
      respuesta(200, { items: [], total: 0, page: 1, size: 20, totales_por_estado: {} }),
    );
    sessionStorage.setItem('sga.sesion', JSON.stringify(token()));
    render(
      <SesionProveedor>
        <MemoryRouter
          initialEntries={['/bandeja?estado=APROBADA']}
          future={{ v7_startTransition: true, v7_relativeSplatPath: true }}
        >
          <Bandeja />
        </MemoryRouter>
      </SesionProveedor>,
    );
    expect(await screen.findByText('No hay solicitudes en este estado.')).toBeInTheDocument();
    expect(fetchSimulado.mock.calls[0][0]).toBe(
      '/api/v1/requerimientos?page=1&size=20&estado=APROBADA',
    );
    expect(screen.getByLabelText(/Estado/)).toHaveValue('APROBADA');
  });
});
