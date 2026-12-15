// 006 (HU11, RF10): gestión de ítems del administrador.
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { GestionItems } from '../../src/paginas/GestionItems';
import { ITEM_INT_1, ITEM_INT_2 } from '../apoyo/catalogo';
import { respuesta, simularFetch } from '../apoyo/respuestas';

const INACTIVO = { ...ITEM_INT_2, activo: false };
const LISTA = [{ ...ITEM_INT_1, activo: true }, INACTIVO];

function renderizar() {
  return render(
    <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <GestionItems />
    </MemoryRouter>,
  );
}

function cuerpoDe(llamada: unknown[]): unknown {
  const init = llamada[1] as RequestInit;
  return init.body ? JSON.parse(init.body as string) : undefined;
}

describe('GestionItems', () => {
  it('lista activos y desactivados; solo los activos se editan o desactivan', async () => {
    simularFetch(respuesta(200, LISTA));
    renderizar();
    const tabla = await screen.findByRole('table');
    const filas = within(tabla).getAllByRole('row');
    expect(filas).toHaveLength(3);
    expect(within(filas[1]).getByText('Activo')).toBeInTheDocument();
    expect(within(filas[2]).getByText('Desactivado')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: `Editar ${ITEM_INT_1.codigo}` })).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: `Editar ${ITEM_INT_2.codigo}` }),
    ).not.toBeInTheDocument();
  });

  it('valida antes de enviar y no llama a la API con datos inválidos', async () => {
    const fetchSimulado = simularFetch(respuesta(200, LISTA));
    renderizar();
    await userEvent.click(await screen.findByRole('button', { name: /Registrar ítem/ }));
    await userEvent.type(screen.getByLabelText('Código'), 'x');
    await userEvent.click(screen.getByRole('button', { name: 'Registrar' }));
    expect(screen.getByText(/Use de 3 a 20 caracteres/)).toBeInTheDocument();
    expect(screen.getByText(/El nombre debe tener/)).toBeInTheDocument();
    expect(fetchSimulado).toHaveBeenCalledTimes(1);
  });

  it('registra un ítem con el código normalizado y recarga la lista', async () => {
    const nuevo = {
      ...ITEM_INT_1,
      id: 'n1',
      codigo: 'INT-011',
      nombre: 'Linterna táctica',
    };
    const fetchSimulado = simularFetch(
      respuesta(200, LISTA),
      respuesta(201, nuevo),
      respuesta(200, [...LISTA, nuevo]),
    );
    renderizar();
    await userEvent.click(await screen.findByRole('button', { name: /Registrar ítem/ }));
    await userEvent.type(screen.getByLabelText('Código'), 'int-011');
    await userEvent.type(screen.getByLabelText('Nombre'), 'Linterna táctica');
    await userEvent.type(screen.getByLabelText('Unidad de medida'), 'unidad');
    await userEvent.type(screen.getByLabelText('Valor unitario (S/)'), '95,5');
    await userEvent.click(screen.getByRole('button', { name: 'Registrar' }));

    expect(await screen.findByText('Se registró el ítem INT-011.')).toBeInTheDocument();
    expect(cuerpoDe(fetchSimulado.mock.calls[1])).toEqual({
      codigo: 'INT-011',
      nombre: 'Linterna táctica',
      categoria: 'INTENDENCIA',
      unidad_medida: 'unidad',
      valor_unitario: '95.50',
    });
    expect(await screen.findByText('Linterna táctica')).toBeInTheDocument();
  });

  it('muestra el 409 de código duplicado', async () => {
    simularFetch(
      respuesta(200, LISTA),
      respuesta(409, {
        codigo: 'CODIGO_DUPLICADO',
        mensaje: 'Ya existe un ítem con ese código.',
      }),
    );
    renderizar();
    await userEvent.click(await screen.findByRole('button', { name: /Registrar ítem/ }));
    await userEvent.type(screen.getByLabelText('Código'), 'INT-001');
    await userEvent.type(screen.getByLabelText('Nombre'), 'Repetido');
    await userEvent.type(screen.getByLabelText('Unidad de medida'), 'unidad');
    await userEvent.type(screen.getByLabelText('Valor unitario (S/)'), '1');
    await userEvent.click(screen.getByRole('button', { name: 'Registrar' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/./);
  });

  it('edita solo nombre, unidad y valor (el código no se envía)', async () => {
    const fetchSimulado = simularFetch(
      respuesta(200, LISTA),
      respuesta(200, { ...ITEM_INT_1, nombre: 'Ración nueva' }),
      respuesta(200, LISTA),
    );
    renderizar();
    await userEvent.click(
      await screen.findByRole('button', {
        name: `Editar ${ITEM_INT_1.codigo}`,
      }),
    );
    expect(screen.queryByLabelText('Código')).not.toBeInTheDocument();
    const nombre = screen.getByLabelText('Nombre');
    await userEvent.clear(nombre);
    await userEvent.type(nombre, 'Ración nueva');
    await userEvent.click(screen.getByRole('button', { name: 'Guardar cambios' }));

    expect(await screen.findByText(`Se guardó el ítem ${ITEM_INT_1.codigo}.`)).toBeInTheDocument();
    const [url, init] = fetchSimulado.mock.calls[1] as [string, RequestInit];
    expect([url, init.method]).toEqual([`/api/v1/catalogo/items/${ITEM_INT_1.id}`, 'PATCH']);
    expect(Object.keys(cuerpoDe(fetchSimulado.mock.calls[1]) as object).sort()).toEqual([
      'nombre',
      'unidad_medida',
      'valor_unitario',
    ]);
  });

  it('desactiva tras confirmar', async () => {
    const fetchSimulado = simularFetch(
      respuesta(200, LISTA),
      respuesta(200, { ...ITEM_INT_1, activo: false }),
      respuesta(
        200,
        LISTA.map((i) => ({ ...i, activo: false })),
      ),
    );
    renderizar();
    await userEvent.click(
      await screen.findByRole('button', {
        name: `Desactivar ${ITEM_INT_1.codigo}`,
      }),
    );
    const dialogo = screen.getByRole('alertdialog');
    await userEvent.click(within(dialogo).getByRole('button', { name: 'Desactivar' }));
    expect(await screen.findByText(/Se desactivó el ítem/)).toBeInTheDocument();
    expect(fetchSimulado.mock.calls[1][0]).toBe(
      `/api/v1/catalogo/items/${ITEM_INT_1.id}/desactivar`,
    );
  });

  it('muestra el error al cargar la lista', async () => {
    simularFetch(respuesta(403, { codigo: 'PROHIBIDO', mensaje: 'x' }));
    renderizar();
    expect(await screen.findByRole('alert')).toBeInTheDocument();
  });
});
