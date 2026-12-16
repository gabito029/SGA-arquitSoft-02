// Bandeja de solicitudes (T063): lista paginada de lo que el usuario ve según su rol y órgano
// (la API aplica data-model.md §7), con filtro por estado, etiquetas de estado y los estados de
// carga y de lista vacía. Es una tabla con encabezados (T101) que en celular se muestra como
// tarjetas, con la etiqueta de cada dato. Arriba, un resumen con los totales por estado de todas las
// solicitudes visibles para el usuario (T110; FR-020 de 004), que llegan en la misma respuesta.
import {
  ChevronLeft,
  ChevronRight,
  CircleArrowRight,
  FilePlus,
  Inbox,
  ListFilter,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api, ErrorApi } from '../api/cliente';
import type { EstadoRequerimiento, PaginaRequerimientos } from '../api/tipos';
import { useSesion } from '../auth/SesionContexto';
import { Cargando } from '../componentes/Cargando';
import { EstadoEtiqueta } from '../componentes/EstadoEtiqueta';
import { Mensaje } from '../componentes/Mensaje';
import { accionPendiente } from '../logica/acciones';
import { estadosFiltrables, etiquetaEstado, resumenPorTono } from '../logica/estados';
import { fechaCorta } from '../logica/formato';
import { MENSAJE_GENERICO } from '../logica/mensajes';
import { estadoDeLaUrl, PARAMETRO_ESTADO } from '../logica/resumen';

export const TAMANO_PAGINA = 20;

export function Bandeja() {
  const { usuario } = useSesion();
  const [pagina, setPagina] = useState(1);
  // El filtro vive en la URL (?estado=...): así las tarjetas de "Mi resumen" lo aplican (006).
  const [parametros, setParametros] = useSearchParams();
  const filtrables = estadosFiltrables(usuario?.rol);
  const estado = estadoDeLaUrl(parametros.get(PARAMETRO_ESTADO), filtrables);
  const [datos, setDatos] = useState<PaginaRequerimientos | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setPagina(1);
  }, [estado]);

  useEffect(() => {
    let vigente = true;
    setError(null);
    setCargando(true);
    api
      .get<PaginaRequerimientos>('/requerimientos', {
        page: pagina,
        size: TAMANO_PAGINA,
        estado: estado || undefined,
      })
      .then((respuesta) => {
        if (vigente) setDatos(respuesta);
      })
      .catch((e: unknown) => {
        if (vigente) setError(e instanceof ErrorApi ? e.message : MENSAJE_GENERICO);
      })
      .finally(() => {
        if (vigente) setCargando(false);
      });
    return () => {
      vigente = false;
    };
  }, [pagina, estado]);

  const totalPaginas = datos ? Math.max(1, Math.ceil(datos.total / datos.size)) : 1;
  const resumen = datos ? resumenPorTono(datos.totales_por_estado) : [];

  return (
    <main className="contenedor contenedor--ancho bandeja">
      <div className="barra">
        <div>
          <p className="antetitulo">Requerimientos</p>
          <div className="barra__titulo">
            <Inbox size={24} />
            <h2>Bandeja de solicitudes</h2>
          </div>
          <p className="barra__subtitulo">
            Todas las solicitudes que su rol puede ver, de la más reciente a la más antigua.
          </p>
        </div>
        {usuario?.rol === 'OFICIAL_LOGISTICA' ? (
          <Link className="boton" to="/solicitudes/nueva">
            <FilePlus size={18} />
            Nueva solicitud
          </Link>
        ) : null}
      </div>
      {resumen.length > 0 ? (
        <section className="resumen" aria-labelledby="titulo-resumen">
          <h3 id="titulo-resumen" className="solo-lectores">
            Resumen por estado
          </h3>
          <ul className="resumen__lista">
            {resumen.map((g) => (
              <li key={g.tono} className={`resumen__tarjeta resumen__tarjeta--${g.tono}`}>
                <span className="resumen__cantidad">{g.cantidad}</span>
                <span className="resumen__etiqueta">{g.etiqueta}</span>
              </li>
            ))}
          </ul>
          <p className="resumen__nota">Totales de todas las solicitudes que puede ver</p>
        </section>
      ) : null}
      <div className="filtros-tarjeta">
        <div className="campo filtros">
          <label className="campo__etiqueta" htmlFor="filtro-estado">
            <ListFilter size={16} />
            Estado
          </label>
          <select
            id="filtro-estado"
            value={estado}
            onChange={(e) => {
              const valor = e.target.value as EstadoRequerimiento | '';
              setParametros(valor ? { [PARAMETRO_ESTADO]: valor } : {});
              setPagina(1);
            }}
          >
            <option value="">Todos</option>
            {filtrables.map((e) => (
              <option key={e} value={e}>
                {etiquetaEstado(e)}
              </option>
            ))}
          </select>
        </div>
      </div>
      {error ? <Mensaje tipo="error">{error}</Mensaje> : null}
      {cargando ? <Cargando /> : null}
      {!cargando && datos && datos.items.length === 0 ? (
        <p>{estado ? 'No hay solicitudes en este estado.' : 'No hay solicitudes para mostrar.'}</p>
      ) : null}
      {datos && datos.items.length > 0 ? (
        <div className="tabla-marco">
          <table className="tabla tabla--bandeja">
            <caption className="solo-lectores">
              Solicitudes visibles para su rol, de la más reciente a la más antigua
            </caption>
            <thead>
              <tr>
                <th scope="col">Código</th>
                <th scope="col">Categoría</th>
                <th scope="col">Unidad</th>
                <th scope="col">Fecha</th>
                <th scope="col">Estado</th>
                <th scope="col">Acción pendiente</th>
              </tr>
            </thead>
            <tbody>
              {datos.items.map((r) => {
                const pendiente = accionPendiente(r.acciones_disponibles);
                return (
                  <tr key={r.id}>
                    <td data-etiqueta="Código">
                      <Link to={`/solicitudes/${r.id}`}>{r.codigo}</Link>
                    </td>
                    <td data-etiqueta="Categoría">
                      {r.categoria === 'INTENDENCIA' ? 'Intendencia' : 'Material de guerra'}
                    </td>
                    <td data-etiqueta="Unidad">{r.unidad.codigo}</td>
                    <td data-etiqueta="Fecha">
                      <time dateTime={r.creado_en}>{fechaCorta(r.creado_en)}</time>
                    </td>
                    <td data-etiqueta="Estado">
                      <EstadoEtiqueta estado={r.estado} />
                    </td>
                    <td data-etiqueta="Acción pendiente">
                      {pendiente ? (
                        <span className="pendiente">
                          <CircleArrowRight size={16} />
                          {pendiente}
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
      {datos && totalPaginas > 1 ? (
        <nav className="paginacion" aria-label="Paginación">
          <button
            type="button"
            className="boton--secundario"
            disabled={pagina <= 1}
            onClick={() => setPagina(pagina - 1)}
          >
            <ChevronLeft size={18} />
            Anterior
          </button>
          <span>
            Página {pagina} de {totalPaginas}
          </span>
          <button
            type="button"
            className="boton--secundario"
            disabled={pagina >= totalPaginas}
            onClick={() => setPagina(pagina + 1)}
          >
            Siguiente
            <ChevronRight size={18} />
          </button>
        </nav>
      ) : null}
    </main>
  );
}
