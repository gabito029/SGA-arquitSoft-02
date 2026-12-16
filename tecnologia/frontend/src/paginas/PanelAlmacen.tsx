// Panel del almacenero (incremento 006, HU14/RF13/RF09): indicadores, stock con su nivel frente al
// umbral, aprobadas por despachar y últimos despachos de su almacén, en una sola vista.
import {
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  Boxes,
  CheckCircle2,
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
import {
  despachosDeHoy,
  distribucionNiveles,
  nivelDe,
  nivelStock,
  ordenarStock,
  type NivelStock,
} from '../logica/panel';

function momento(iso: string | null): string {
  if (!iso) return '—';
  const { fecha, hora } = fechaHora(iso);
  return `${fecha} ${hora}`;
}

type Tono = 'neutral' | 'alerta' | 'correcto' | 'pendiente';

const ETIQUETA_NIVEL: Record<NivelStock, string> = {
  bajo: 'Stock bajo',
  limite: 'En el umbral',
  optimo: 'Óptimo',
};

const ICONO_NIVEL: Record<NivelStock, LucideIcon> = {
  bajo: AlertOctagon,
  limite: AlertTriangle,
  optimo: CheckCircle2,
};

function PildoraNivel({ nivel }: { nivel: NivelStock }) {
  const Icono = ICONO_NIVEL[nivel];
  return (
    <span className={`pildora pildora--${nivel}`}>
      <Icono size={14} aria-hidden />
      {ETIQUETA_NIVEL[nivel]}
    </span>
  );
}

function Indicador({
  icono: Icono,
  valor,
  etiqueta,
  nota,
  pildora,
  tono = 'neutral',
}: {
  icono: LucideIcon;
  valor: number;
  etiqueta: string;
  nota: string;
  pildora?: string;
  tono?: Tono;
}) {
  return (
    <li className={`kpi kpi--${tono}`}>
      <span className="kpi__etiqueta">{etiqueta}</span>
      <span className="kpi__icono" aria-hidden>
        <Icono size={18} />
      </span>
      <span className="kpi__valor">{valor}</span>
      {pildora ? <span className="kpi__pildora">{pildora}</span> : null}
      <span className="kpi__nota">{nota}</span>
    </li>
  );
}

function AvisoCritico({ alertas }: { alertas: PanelAlmacenDatos['alertas'] }) {
  if (alertas.length === 0) return null;
  return (
    <div className="aviso-critico">
      <AlertTriangle size={18} aria-hidden />
      <p>
        <strong>Stock bajo el umbral:</strong>{' '}
        {alertas.map((a, n) => (
          <span key={a.item.id}>
            {n > 0 ? '; ' : null}
            <code>{a.item.codigo}</code> {a.item.nombre} (quedan{' '}
            {cantidadConUnidad(a.cantidad, a.item.unidad_medida)}; umbral {a.umbral})
          </span>
        ))}
        .
      </p>
    </div>
  );
}

function EstadoInventario({ stock }: { stock: PanelAlmacenDatos['stock'] }) {
  const cuenta = distribucionNiveles(stock);
  const total = stock.length || 1;
  return (
    <section className="tarjeta" aria-labelledby="titulo-estado-inventario">
      <h3 id="titulo-estado-inventario">Estado del inventario</h3>
      <p className="tarjeta__subtitulo">Ítems por nivel respecto a su umbral</p>
      <ul className="distribucion">
        {(['optimo', 'limite', 'bajo'] as const).map((nivel) => (
          <li key={nivel}>
            <span className="distribucion__fila">
              <span>{nivel === 'bajo' ? 'Bajo umbral' : ETIQUETA_NIVEL[nivel]}</span>
              <span className={`distribucion__cifra distribucion__cifra--${nivel}`}>
                {cuenta[nivel]} {cuenta[nivel] === 1 ? 'ítem' : 'ítems'} (
                {Math.round((cuenta[nivel] / total) * 100)} %)
              </span>
            </span>
            <span className="distribucion__pista" aria-hidden>
              <span
                className={`distribucion__barra distribucion__barra--${nivel}`}
                style={{ width: `${(cuenta[nivel] / total) * 100}%` }}
              />
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Tablero({ datos }: { datos: PanelAlmacenDatos }) {
  const stock = ordenarStock(datos.stock);
  const bajos = datos.stock.filter((s) => s.bajo_umbral).length;
  const hoy = despachosDeHoy(datos.despachos_recientes);
  return (
    <>
      <AvisoCritico alertas={datos.alertas} />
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
          pildora={bajos === 0 ? 'Sin alertas' : 'Crítico'}
          tono={bajos === 0 ? 'correcto' : 'alerta'}
        />
        <Indicador
          icono={ClipboardList}
          valor={datos.por_despachar.length}
          etiqueta="Por despachar"
          nota="solicitudes aprobadas"
          pildora={datos.por_despachar.length > 0 ? 'Aprobadas' : undefined}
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
          <div className="tablero__cabecera">
            <h3 id="titulo-stock">Stock</h3>
            <span className="tablero__nota">Ordenado por urgencia de reposición</span>
          </div>
          <div className="tabla-contenedor">
            <table className="tabla tabla--stock">
              <thead>
                <tr>
                  <th scope="col">Código</th>
                  <th scope="col">Ítem</th>
                  <th scope="col">Nivel</th>
                  <th scope="col" className="celda--numero">
                    Cantidad
                  </th>
                  <th scope="col" className="celda--numero">
                    Umbral
                  </th>
                </tr>
              </thead>
              <tbody>
                {stock.map((s) => {
                  const nivel = nivelDe(s);
                  return (
                    <tr key={s.item.id} className={`fila--${nivel === 'bajo' ? 'alerta' : nivel}`}>
                      <td className="celda--codigo">{s.item.codigo}</td>
                      <td>{s.item.nombre}</td>
                      <td>
                        <span className="nivel-celda">
                          <PildoraNivel nivel={nivel} />
                          <span className="nivel" aria-hidden>
                            <span
                              className={`nivel__barra nivel__barra--${nivel}`}
                              style={{ width: `${nivelStock(s.cantidad, s.umbral)}%` }}
                            />
                            <span className="nivel__umbral" />
                          </span>
                        </span>
                      </td>
                      <td className="celda--numero">
                        {cantidadConUnidad(s.cantidad, s.item.unidad_medida)}
                      </td>
                      <td className="celda--numero">{s.umbral}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <p className="tablero__nota">
            La barra llega al doble del umbral; la marca del medio es el umbral.
          </p>
        </section>

        <div className="tablero__lateral">
          <EstadoInventario stock={datos.stock} />

          <section className="tablero__bloque" aria-labelledby="titulo-por-despachar">
            <div className="tablero__cabecera">
              <h3 id="titulo-por-despachar">Por despachar</h3>
            </div>
            {datos.por_despachar.length === 0 ? (
              <p className="tablero__vacio">No hay solicitudes aprobadas esperando despacho.</p>
            ) : (
              <ul className="pendientes">
                {datos.por_despachar.map((p) => (
                  <li key={p.id} className="pendientes__fila">
                    <div className="pendientes__cabecera">
                      <strong className="pendientes__codigo">{p.codigo}</strong>
                      <span className="pildora pildora--optimo">Por despachar</span>
                      <span className="pendientes__monto">
                        {p.monto_total ? formatoSoles(p.monto_total) : '—'}
                      </span>
                    </div>
                    <span className="pendientes__meta">
                      Unidad {p.unidad} · Aprobada {momento(p.aprobada_en)}
                    </span>
                    <Link
                      to={`/solicitudes/${p.id}`}
                      className="boton boton--compacto pendientes__accion"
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
            <div className="tablero__cabecera">
              <h3 id="titulo-despachos">Despachos recientes</h3>
            </div>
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
          <p className="barra__subtitulo">
            Existencias, alertas de umbral y solicitudes aprobadas listas para despacho.
          </p>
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
