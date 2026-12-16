// Panel del almacenero (incremento 006, HU14/RF13/RF09): indicadores, stock con su nivel frente al
// umbral, aprobadas por despachar y últimos despachos de su almacén, en una sola vista.
import {
  AlertTriangle,
  ArrowRight,
  Boxes,
  ClipboardList,
  LayoutDashboard,
  RefreshCw,
  Truck,
  type LucideIcon,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ErrorApi } from '../api/cliente';
import { panelAlmacen, type PanelAlmacenDatos } from '../api/reportes';
import { Cargando } from '../componentes/Cargando';
import { Mensaje } from '../componentes/Mensaje';
import { cantidadConUnidad, fechaHora, formatoSoles } from '../logica/formato';
import { MENSAJE_GENERICO } from '../logica/mensajes';
import { despachosDeHoy, nivelStock, ordenarStock } from '../logica/panel';

function momento(iso: string | null): string {
  if (!iso) return '—';
  const { fecha, hora } = fechaHora(iso);
  return `${fecha} ${hora}`;
}

type Tono = 'neutral' | 'alerta' | 'correcto' | 'pendiente';

function Indicador({
  icono: Icono,
  valor,
  etiqueta,
  nota,
  tono = 'neutral',
}: {
  icono: LucideIcon;
  valor: number;
  etiqueta: string;
  nota: string;
  tono?: Tono;
}) {
  return (
    <li className={`kpi kpi--${tono}`}>
      <span className="kpi__icono" aria-hidden>
        <Icono size={22} />
      </span>
      <span className="kpi__valor">{valor}</span>
      <span className="kpi__etiqueta">{etiqueta}</span>
      <span className="kpi__nota">{nota}</span>
    </li>
  );
}

function Tablero({ datos }: { datos: PanelAlmacenDatos }) {
  const stock = ordenarStock(datos.stock);
  const bajos = datos.stock.filter((s) => s.bajo_umbral).length;
  const hoy = despachosDeHoy(datos.despachos_recientes);
  return (
    <>
      <ul className="kpis" aria-label="Indicadores del almacén">
        <Indicador
          icono={Boxes}
          valor={datos.stock.length}
          etiqueta="Productos en stock"
          nota="ítems con existencias registradas"
        />
        <Indicador
          icono={AlertTriangle}
          valor={bajos}
          etiqueta="Bajo umbral"
          nota={bajos === 0 ? 'ningún material en alerta' : 'reponer cuanto antes'}
          tono={bajos === 0 ? 'correcto' : 'alerta'}
        />
        <Indicador
          icono={ClipboardList}
          valor={datos.por_despachar.length}
          etiqueta="Por despachar"
          nota="solicitudes aprobadas"
          tono={datos.por_despachar.length > 0 ? 'pendiente' : 'neutral'}
        />
        <Indicador
          icono={Truck}
          valor={hoy}
          etiqueta="Despachos hoy"
          nota={`${datos.despachos_recientes.length} recientes en total`}
        />
      </ul>

      <div className="tablero">
        <section className="tablero__bloque tablero__bloque--stock" aria-labelledby="titulo-stock">
          <h3 id="titulo-stock">Stock</h3>
          <div className="tabla-contenedor">
            <table className="tabla tabla--stock">
              <thead>
                <tr>
                  <th scope="col">Código</th>
                  <th scope="col">Ítem</th>
                  <th scope="col">Nivel</th>
                  <th scope="col">Cantidad</th>
                  <th scope="col">Umbral</th>
                </tr>
              </thead>
              <tbody>
                {stock.map((s) => (
                  <tr key={s.item.id} className={s.bajo_umbral ? 'fila--alerta' : undefined}>
                    <td className="celda--codigo">{s.item.codigo}</td>
                    <td>
                      {s.item.nombre}
                      {s.bajo_umbral ? (
                        <span className="etiqueta-alerta">
                          <AlertTriangle size={14} aria-hidden />
                          Stock bajo
                        </span>
                      ) : null}
                    </td>
                    <td>
                      <span className="nivel" aria-hidden>
                        <span
                          className={`nivel__barra${s.bajo_umbral ? ' nivel__barra--bajo' : ''}`}
                          style={{ width: `${nivelStock(s.cantidad, s.umbral)}%` }}
                        />
                        <span className="nivel__umbral" />
                      </span>
                    </td>
                    <td className="celda--numero">
                      {cantidadConUnidad(s.cantidad, s.item.unidad_medida)}
                    </td>
                    <td className="celda--numero">{s.umbral}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="tablero__nota">
            La barra llega al doble del umbral; la marca del medio es el umbral.
          </p>
        </section>

        <div className="tablero__lateral">
          <section className="tablero__bloque" aria-labelledby="titulo-por-despachar">
            <h3 id="titulo-por-despachar">Por despachar</h3>
            {datos.por_despachar.length === 0 ? (
              <p className="tablero__vacio">No hay solicitudes aprobadas esperando despacho.</p>
            ) : (
              <ul className="pendientes">
                {datos.por_despachar.map((p) => (
                  <li key={p.id} className="pendientes__fila">
                    <div>
                      <strong className="pendientes__codigo">{p.codigo}</strong>
                      <span className="pendientes__meta">
                        {p.unidad} · {p.monto_total ? formatoSoles(p.monto_total) : '—'}
                      </span>
                      <span className="pendientes__meta">Aprobada {momento(p.aprobada_en)}</span>
                    </div>
                    <Link
                      to={`/solicitudes/${p.id}`}
                      className="boton boton--compacto"
                      aria-label={`Ver detalle de ${p.codigo}`}
                    >
                      Ver detalle
                      <ArrowRight size={16} />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="tablero__bloque" aria-labelledby="titulo-despachos">
            <h3 id="titulo-despachos">Despachos recientes</h3>
            {datos.despachos_recientes.length === 0 ? (
              <p className="tablero__vacio">Todavía no hay despachos.</p>
            ) : (
              <ul className="despachos">
                {datos.despachos_recientes.map((d) => (
                  <li key={`${d.id}-${d.despachado_en}`} className="despachos__fila">
                    <Link to={`/solicitudes/${d.id}`}>{d.codigo}</Link>
                    <span>{d.unidad}</span>
                    <span className="despachos__meta">
                      {momento(d.despachado_en)} · {d.despachado_por}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>
    </>
  );
}

export function PanelAlmacen() {
  const [datos, setDatos] = useState<PanelAlmacenDatos | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [recarga, setRecarga] = useState(0);

  useEffect(() => {
    let vigente = true;
    setError(null);
    panelAlmacen()
      .then((r) => {
        if (vigente) setDatos(r);
      })
      .catch((e: unknown) => {
        if (vigente) setError(e instanceof ErrorApi ? e.message : MENSAJE_GENERICO);
      });
    return () => {
      vigente = false;
    };
  }, [recarga]);

  return (
    <main className="contenedor contenedor--ancho">
      <div className="barra">
        <div>
          <p className="antetitulo">{datos?.almacen?.nombre ?? 'Almacén'}</p>
          <div className="barra__titulo">
            <LayoutDashboard size={24} />
            <h2>Panel del almacén</h2>
          </div>
        </div>
        {/* El panel no usa caché (DV-11): Actualizar vuelve a leer el estado actual. */}
        <button
          type="button"
          className="boton--secundario"
          onClick={() => {
            setDatos(null);
            setRecarga((n) => n + 1);
          }}
        >
          <RefreshCw size={18} />
          Actualizar
        </button>
      </div>
      {error ? <Mensaje tipo="error">{error}</Mensaje> : null}
      {!datos && !error ? <Cargando /> : null}
      {datos && !datos.almacen ? <p>Su usuario no tiene un almacén asignado.</p> : null}
      {datos?.almacen ? <Tablero datos={datos} /> : null}
    </main>
  );
}
