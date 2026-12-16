// Gestión de ítems del administrador (incremento 006, HU11/RF10): lista todos los ítems (también
// los desactivados), registra uno nuevo, edita nombre, unidad y valor, y desactiva con
// confirmación. El código y la categoría no se editan. La API vuelve a validar y audita cada cambio.
import { PackagePlus, Pencil, Ban, Boxes } from 'lucide-react';
import { useEffect, useState } from 'react';
import { ErrorApi } from '../api/cliente';
import { desactivarItem, editarItem, listarTodosLosItems, registrarItem } from '../api/items';
import type { Categoria, Item } from '../api/tipos';
import { Cargando } from '../componentes/Cargando';
import { DialogoConfirmacion } from '../componentes/DialogoConfirmacion';
import { Campo, Formulario } from '../componentes/Formulario';
import { Mensaje } from '../componentes/Mensaje';
import { formatoSoles } from '../logica/formato';
import { MENSAJE_GENERICO } from '../logica/mensajes';
import {
  normalizarCodigo,
  normalizarValor,
  validarItem,
  type ErroresItem,
  type FormularioItem,
} from '../logica/validacionItem';

const VACIO: FormularioItem = {
  codigo: '',
  nombre: '',
  unidad_medida: '',
  valor_unitario: '',
};

const CATEGORIAS: { valor: Categoria; etiqueta: string }[] = [
  { valor: 'INTENDENCIA', etiqueta: 'Intendencia' },
  { valor: 'MATERIAL_GUERRA', etiqueta: 'Material de guerra' },
];

function etiquetaCategoria(categoria: Categoria): string {
  return CATEGORIAS.find((c) => c.valor === categoria)?.etiqueta ?? categoria;
}

/** Errores de la API por campo (422) en el formato del formulario. */
function erroresDeApi(e: ErrorApi): ErroresItem {
  const errores: ErroresItem = {};
  for (const d of e.detalles) {
    if (d.campo in VACIO) errores[d.campo as keyof FormularioItem] = d.mensaje;
  }
  return errores;
}

export function GestionItems() {
  const [items, setItems] = useState<Item[] | null>(null);
  const [errorLista, setErrorLista] = useState<string | null>(null);
  const [recarga, setRecarga] = useState(0);

  // null: formulario cerrado; '' : alta; id: edición de ese ítem.
  const [editando, setEditando] = useState<string | null>(null);
  const [datos, setDatos] = useState<FormularioItem>(VACIO);
  const [categoria, setCategoria] = useState<Categoria>('INTENDENCIA');
  const [errores, setErrores] = useState<ErroresItem>({});
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [aviso, setAviso] = useState<string | null>(null);
  const [porDesactivar, setPorDesactivar] = useState<Item | null>(null);

  useEffect(() => {
    let vigente = true;
    setErrorLista(null);
    listarTodosLosItems()
      .then((r) => {
        if (vigente) setItems(r);
      })
      .catch((e: unknown) => {
        if (vigente) setErrorLista(e instanceof ErrorApi ? e.message : MENSAJE_GENERICO);
      });
    return () => {
      vigente = false;
    };
  }, [recarga]);

  function abrirAlta() {
    setEditando('');
    setDatos(VACIO);
    setCategoria('INTENDENCIA');
    setErrores({});
    setError(null);
    setAviso(null);
  }

  function abrirEdicion(item: Item) {
    setEditando(item.id);
    setDatos({
      codigo: item.codigo,
      nombre: item.nombre,
      unidad_medida: item.unidad_medida,
      valor_unitario: item.valor_unitario,
    });
    setCategoria(item.categoria);
    setErrores({});
    setError(null);
    setAviso(null);
  }

  function cerrar() {
    setEditando(null);
    setErrores({});
    setError(null);
  }

  async function guardar() {
    const esAlta = editando === '';
    const nuevos = validarItem(datos, !esAlta);
    setErrores(nuevos);
    setError(null);
    if (Object.keys(nuevos).length > 0) return;

    const valor = normalizarValor(datos.valor_unitario) ?? datos.valor_unitario;
    setEnviando(true);
    try {
      const guardado = esAlta
        ? await registrarItem({
            codigo: normalizarCodigo(datos.codigo),
            nombre: datos.nombre.trim(),
            categoria,
            unidad_medida: datos.unidad_medida.trim(),
            valor_unitario: valor,
          })
        : await editarItem(editando as string, {
            nombre: datos.nombre.trim(),
            unidad_medida: datos.unidad_medida.trim(),
            valor_unitario: valor,
          });
      setAviso(
        esAlta
          ? `Se registró el ítem ${guardado.codigo}.`
          : `Se guardó el ítem ${guardado.codigo}.`,
      );
      setEditando(null);
      setRecarga((n) => n + 1);
    } catch (e) {
      if (e instanceof ErrorApi) {
        setErrores(erroresDeApi(e));
        setError(e.message);
      } else {
        setError(MENSAJE_GENERICO);
      }
    } finally {
      setEnviando(false);
    }
  }

  async function confirmarDesactivar() {
    if (!porDesactivar) return;
    setEnviando(true);
    try {
      const item = await desactivarItem(porDesactivar.id);
      setAviso(`Se desactivó el ítem ${item.codigo}. Ya no se puede pedir en solicitudes nuevas.`);
      setRecarga((n) => n + 1);
    } catch (e) {
      setAviso(null);
      setErrorLista(e instanceof ErrorApi ? e.message : MENSAJE_GENERICO);
    } finally {
      setEnviando(false);
      setPorDesactivar(null);
    }
  }

  function campo(nombre: keyof FormularioItem, etiqueta: string, ayuda?: string) {
    const id = `item-${nombre}`;
    return (
      <Campo id={id} etiqueta={etiqueta} error={errores[nombre]}>
        <input
          id={id}
          value={datos[nombre]}
          placeholder={ayuda}
          aria-invalid={errores[nombre] ? true : undefined}
          aria-describedby={errores[nombre] ? `${id}-error` : undefined}
          onChange={(e) => setDatos({ ...datos, [nombre]: e.target.value })}
        />
      </Campo>
    );
  }

  const esAlta = editando === '';

  return (
    <main className="contenedor">
      <div className="barra">
        <div>
          <p className="antetitulo">Catálogo</p>
          <div className="barra__titulo">
            <Boxes size={24} />
            <h2>Gestión de ítems</h2>
          </div>
        </div>
        {editando === null ? (
          <button type="button" className="boton" onClick={abrirAlta}>
            <PackagePlus size={18} />
            Registrar ítem
          </button>
        ) : null}
      </div>

      {aviso ? <Mensaje tipo="exito">{aviso}</Mensaje> : null}

      {editando !== null ? (
        <Formulario
          titulo={esAlta ? 'Nuevo ítem' : `Editar ${datos.codigo}`}
          enviando={enviando}
          error={error}
          onEnviar={guardar}
        >
          {esAlta ? (
            campo('codigo', 'Código', 'INT-011')
          ) : (
            <p>
              Código <strong>{datos.codigo}</strong> · {etiquetaCategoria(categoria)} (no se pueden
              cambiar)
            </p>
          )}
          {campo('nombre', 'Nombre')}
          {esAlta ? (
            <Campo id="item-categoria" etiqueta="Categoría">
              <select
                id="item-categoria"
                value={categoria}
                onChange={(e) => setCategoria(e.target.value as Categoria)}
              >
                {CATEGORIAS.map((c) => (
                  <option key={c.valor} value={c.valor}>
                    {c.etiqueta}
                  </option>
                ))}
              </select>
            </Campo>
          ) : null}
          {campo('unidad_medida', 'Unidad de medida', 'unidad')}
          {campo('valor_unitario', 'Valor unitario (S/)', '95.00')}
          <div className="acciones">
            <button type="submit" className="boton">
              {esAlta ? 'Registrar' : 'Guardar cambios'}
            </button>
            <button type="button" className="boton--secundario" onClick={cerrar}>
              Cancelar
            </button>
          </div>
        </Formulario>
      ) : null}

      {porDesactivar ? (
        <DialogoConfirmacion
          titulo={`Desactivar ${porDesactivar.codigo}`}
          advertencia="En esta versión un ítem desactivado no se puede reactivar."
          confirmar="Desactivar"
          enviando={enviando}
          onConfirmar={confirmarDesactivar}
          onCancelar={() => setPorDesactivar(null)}
        >
          <p>
            {porDesactivar.nombre} dejará de aparecer en el catálogo y no se podrá pedir en
            solicitudes nuevas. Las solicitudes que ya lo tienen siguen su curso.
          </p>
        </DialogoConfirmacion>
      ) : null}

      {errorLista ? <Mensaje tipo="error">{errorLista}</Mensaje> : null}
      {!items && !errorLista ? <Cargando /> : null}
      {items && items.length === 0 ? <p>El catálogo no tiene ítems.</p> : null}
      {items && items.length > 0 ? (
        <div className="tabla-contenedor">
          <table className="tabla">
            <caption className="solo-lectores">Ítems del catálogo, activos y desactivados</caption>
            <thead>
              <tr>
                <th scope="col">Código</th>
                <th scope="col">Nombre</th>
                <th scope="col">Categoría</th>
                <th scope="col">Unidad</th>
                <th scope="col">Valor</th>
                <th scope="col">Estado</th>
                <th scope="col">Acciones</th>
              </tr>
            </thead>
            <tbody>
              {items.map((i) => {
                const activo = i.activo !== false;
                return (
                  <tr key={i.id}>
                    <td className="celda--codigo">{i.codigo}</td>
                    <td>{i.nombre}</td>
                    <td>{etiquetaCategoria(i.categoria)}</td>
                    <td>{i.unidad_medida}</td>
                    <td>{formatoSoles(i.valor_unitario)}</td>
                    <td>{activo ? 'Activo' : 'Desactivado'}</td>
                    <td>
                      {activo ? (
                        <span className="acciones-fila">
                          <button
                            type="button"
                            className="boton--secundario boton--compacto"
                            aria-label={`Editar ${i.codigo}`}
                            onClick={() => abrirEdicion(i)}
                          >
                            <Pencil size={16} />
                            Editar
                          </button>
                          <button
                            type="button"
                            className="boton--secundario boton--compacto"
                            aria-label={`Desactivar ${i.codigo}`}
                            onClick={() => {
                              setAviso(null);
                              setPorDesactivar(i);
                            }}
                          >
                            <Ban size={16} />
                            Desactivar
                          </button>
                        </span>
                      ) : (
                        '—'
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : null}
    </main>
  );
}
