// Tablero «Monitores»: la operación de un día (HFD, punta SMEC, indisponibilidades), cómo fue el periodo
// (tres monitores con comparaciones y tendencia) y si los datos están al día.
// Cada cifra lleva su nivel de dato y su fecha; sin meta aprobada no hay semáforo.
import { conTemaClaro } from "../tema";
import { lazy, Suspense, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { Rail, ShellContext } from "../shell";
import Chart from "../components/Chart";
import { Close, Refresh } from "../icons";
import { useDialog } from "../useDialog";

const HChart = lazy(() => import("../components/HChart"));

const REFRESCO_MS = 5 * 60 * 1000;
const PERIODOS = [
  { id: "ayer", label: "Ayer" },
  { id: "mes_en_curso", label: "Mes en curso" },
  { id: "", label: "Último mes completo" },
  { id: "anio", label: "Año" },
];

const num = (v, dec) => (v == null ? "-"
  : new Intl.NumberFormat("es-BO", { minimumFractionDigits: dec, maximumFractionDigits: dec }).format(v));
const fecha = (iso, conHora) => {
  if (!iso) return "-";
  const [d, t] = iso.split("T");
  const f = d.split("-").reverse().join("/");
  return conHora && t && !t.startsWith("00:00:00") ? `${f} ${t.slice(0, 5)}` : f;
};
const hora = (iso) => (iso ? iso.split("T")[1].slice(0, 5) : "-");
const minutosDesde = (iso, ahora) => Math.max(0, Math.round((new Date(ahora) - new Date(iso)) / 60000) - 15);

async function getJson(url) {
  const r = await fetch(url);
  if (!r.ok) {
    let detail = `Error ${r.status}`;
    try { detail = (await r.json()).detail || detail; } catch { /* sin JSON */ }
    throw new Error(detail);
  }
  return r.json();
}

// ───────────────────────────── Día ─────────────────────────────

const hoyLocal = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};

// Refresco cada 5 min: sólo para hoy, con Monitores a la vista y la pestaña visible.
function useRefresco(activo, cargar) {
  useEffect(() => {
    if (!activo) return undefined;
    const t = setInterval(() => { if (!document.hidden) cargar(); }, REFRESCO_MS);
    const vis = () => { if (!document.hidden) cargar(); };
    document.addEventListener("visibilitychange", vis);
    return () => { clearInterval(t); document.removeEventListener("visibilitychange", vis); };
  }, [activo, cargar]);
}

function Dia() {
  // Los módulos quedan montados: sólo se refresca si Monitores está a la vista.
  const visible = useContext(ShellContext).modulo === "monitores";
  const [dia, setDia] = useState(hoyLocal);
  const [data, setData] = useState(null);
  const [ahoraData, setAhoraData] = useState(null);
  const [error, setError] = useState(null);
  const [pausado, setPausado] = useState(false);
  const [cargando, setCargando] = useState(false);
  const hoy = hoyLocal();
  const esHoy = dia === hoy;

  const cargar = useCallback(() => {
    setCargando(true);
    Promise.all([getJson(`/api/tablero/dia?fecha=${dia}`), getJson("/api/tablero/ahora")])
      .then(([d, a]) => { setData(d); setAhoraData(a); setError(null); })
      .catch((e) => setError(e.message))   // conserva el último valor
      .finally(() => setCargando(false));
  }, [dia]);

  useEffect(() => { cargar(); }, [cargar]);
  useRefresco(esHoy && visible && !pausado, cargar);

  const hfd = data?.hfd;
  const ind = data?.indisponibles;
  return (
    <section className="mon-ahora" aria-labelledby="mon-dia-t">
      <header className="mon-sec-head">
        <h2 id="mon-dia-t">Operación del día</h2>
        <label className="mon-fecha"><span className="sr-only">Fecha</span>
          <input type="date" value={dia} max={hoy} onChange={(e) => e.target.value && setDia(e.target.value)} /></label>
        {ahoraData?.smec_ultimo_dia && dia !== ahoraData.smec_ultimo_dia && (
          <button type="button" className="pill-btn" onClick={() => setDia(ahoraData.smec_ultimo_dia)}>Último día SMEC</button>
        )}
        {!esHoy && <button type="button" className="pill-btn" onClick={() => setDia(hoy)}>Hoy</button>}
        <span className="mon-meta">
          {data ? `Consultado ${hora(data.generado)}` : "Cargando…"}
          {esHoy && pausado && " · actualización automática en pausa"}
        </span>
        <span className="mon-acciones">
          <button type="button" className="pill-btn" onClick={cargar} disabled={cargando}>
            <Refresh size={12} /> {cargando ? "Actualizando…" : "Actualizar"}</button>
          {esHoy && <button type="button" className="pill-btn" onClick={() => setPausado((p) => !p)}>
            {pausado ? "Reanudar" : "Pausar"}</button>}
        </span>
      </header>
      {error && <div className="error-box" role="alert">No se pudo actualizar: {error}
        {data && " Se muestra el último valor."}</div>}
      <div aria-live="polite">
        {ahoraData?.alertas.length > 0 && (
          <ul className="mon-alertas">
            {ahoraData.alertas.map((a) => (
              <li key={a.texto} className={a.nivel === "alta" ? "error-box" : "warn-box"}>
                <span aria-hidden="true">{"⚠︎"}</span> {a.texto}</li>
            ))}
          </ul>
        )}
      </div>
      {data && data.fecha === dia && (
        <>
          <div className="mon-ahora-grid">
            <div className="mon-bloque">
              <div className="mon-etq">Demanda del SIN</div>
              {hfd ? <>
                {esHoy ? (
                  <div className="mon-cifra">{num(hfd.ultima.mw, 0)} <span className="mon-unidad">MW</span>
                    <span className="mon-cifra-2">demanda actual ({hora(hfd.ultima.hora)})</span></div>
                ) : (
                  <div className="mon-cifra">{num(hfd.maxima.mw, 0)} <span className="mon-unidad">MW</span>
                    <span className="mon-cifra-2">máx. del día</span></div>
                )}
                <div className="mon-sub">Máx. del día <b>{num(hfd.maxima.mw, 0)} MW</b> a las {hora(hfd.maxima.hora)}
                  {" · "}Mín. del día <b>{num(hfd.minima.mw, 0)} MW</b> a las {hora(hfd.minima.hora)}</div>
                <Fuente rotulo="HFD operativo"
                  fecha={esHoy ? `intervalo ${hora(hfd.fecha_dato)} · hace ${minutosDesde(hfd.fecha_dato, data.generado)} min`
                    : `${hfd.intervalos} de 96 intervalos · ${fecha(data.fecha)}`} />
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 8 }}>
                  <BotonBloque bloque="demanda" fecha={dia} hora={esHoy ? hora(hfd.ultima.hora) : hora(hfd.maxima.hora)} />
                  <BotonBloque bloque="curvas" fecha={dia} etiqueta="Ver los 96 intervalos" />
                </div>
              </> : <p className="mon-nota">HFD sin datos para este día.</p>}
            </div>
            <div className="mon-bloque">
              <div className="mon-etq">Potencia de punta{data.dia_smec === data.fecha ? " del día"
                : data.punta.valor != null ? ` · ${fecha(data.dia_smec)}` : ""}</div>
              {data.dia_smec !== data.fecha && data.punta.valor != null && (
                <p className="mon-aviso-smec">SMEC todavía no tiene el {fecha(data.fecha)}: se carga al cerrar la transacción diaria.</p>
              )}
              {data.punta.valor != null ? <>
                <div className={`mon-cifra${data.dia_smec !== data.fecha ? " mon-cifra--previa" : ""}`}>
                  <Cifra k={{ ...data.punta, unidad: "MW" }}>
                  {num(data.punta.valor, 1)} <span className="mon-unidad">MW</span></Cifra></div>
                <div className="mon-sub">a las {hora(data.punta.detalle.fecha_hora)}
                  {data.energia.valor != null && <> · Demanda de energía <b>{num(data.energia.valor * 1000, 1)} MWh</b></>}</div>
                <Fuente rotulo="SMEC oficial" fecha={`retiros del ${fecha(data.dia_smec)}`} />
                <BotonBloque bloque="punta" fecha={data.dia_smec} />
              </> : <>
                <p className="mon-nota">SMEC todavía no tiene este día: se carga al cerrar la transacción diaria.</p>
                <Fuente rotulo="SMEC oficial" fecha={`último día cargado ${fecha(ahoraData?.smec_ultimo_dia)}`} />
              </>}
            </div>
            <div className="mon-bloque">
              <div className="mon-etq">{esHoy ? "Unidades indisponibles ahora" : "Unidades con indisponibilidad en el día"}</div>
              <div className="mon-cifra">{ind.unidades.length} <span className="mon-unidad">unidades</span>
                {esHoy && <span className="mon-cifra-2">{num(ind.mw, 0)} MW</span>}</div>
              <Indisponibles ind={ind} esHoy={esHoy} />
              <Fuente rotulo="Registro de eventos"
                fecha={esHoy ? `Indisponibilidad Programada y Forzada abierta al ${fecha(ind.fecha_dato, true)}` : `Indisponibilidad Programada y Forzada del ${fecha(data.fecha)}`} />
              <BotonBloque bloque="indisponibles" fecha={dia} />
            </div>
          </div>
          <PotenciaParque p={data.potencia} esHoy={esHoy} fechaDia={data.fecha} />
          <Temperaturas temps={data.temperaturas} fechaDia={data.fecha} esHoy={esHoy}
            punta={data.dia_smec === data.fecha ? data.punta : { valor: null }} />
          {hfd && (
            <div className="mon-curvas">
              <figure className="mon-curva">
                <figcaption>Curva de demanda del SIN (MW, HFD operativo)</figcaption>
                <Chart series={[{ name: "Demanda del SIN", values: hfd.demanda }]} labels={hfd.etiquetas} unit="MW" />
              </figure>
              <figure className="mon-curva">
                <figcaption>Curva de generación por fuente (MW, HFD operativo; no se grafica la Exportación)</figcaption>
                <Chart series={hfd.generacion.map((g) => ({ name: g.nombre, values: g.valores }))}
                  labels={hfd.etiquetas} unit="MW" />
              </figure>
            </div>
          )}
        </>
      )}
      {ahoraData && <div className="mon-hoy"><Salud data={ahoraData} /></div>}
    </section>
  );
}

// Pop-up genérico «cómo se compone»: la tabla que suma una cifra (indicador o bloque del día) y su descarga
// a Excel. `url` trae {periodo, columnas, filas, total, nota, fuente}; `excel` es la misma consulta para /exportar.
const celda = (c, v) => (v == null ? "-" : c.fmt === "exacto" ? new Intl.NumberFormat("es-BO", { maximumFractionDigits: 6 }).format(v)
  : c.fmt === "pct" || c.fmt === "dec2" ? num(v, 2) : c.fmt === "fecha_hora" ? fecha(v, true)
    : fecha(v) === "-" || c.key !== "fecha" ? v : fecha(v));

function PopupDetalle({ titulo, url, excel, extra, cifra, rotulo, onClose }) {
  const [d, setD] = useState(null);
  const [error, setError] = useState(null);
  const ref = useDialog(onClose);
  useEffect(() => {
    let vivo = true;
    setD(null); setError(null);
    getJson(url).then((x) => { if (vivo) setD(x); }).catch((e) => { if (vivo) setError(e.message); });
    return () => { vivo = false; };
  }, [url]);
  return (
    <div className="modal-overlay">
      <div ref={ref} className="modal modal--wide" role="dialog" aria-modal="true" aria-labelledby="mon-di-t">
        <div className="modal-head">
          <h2 id="mon-di-t">{titulo}</h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Cerrar"><Close /></button>
        </div>
        <div className="modal-body">
          {extra}
          {error && <div className="error-box" role="alert">{error}</div>}
          {!d && !error && <div className="results-state"><span className="spinner" /> Cargando…</div>}
          {d && (
            <>
              <p>{d.periodo}{cifra}
                {" "}<a className="pill-btn" href={`/api/tablero/exportar?${excel}`} download>Descargar Excel</a></p>
              {d.nota && <p className="mon-nota">{d.nota}</p>}
              <div className="mon-tabla-wrap mon-tabla-wrap--auto">
                <table className="mon-tabla">
                  <thead><tr>{d.columnas.map((c) => <th key={c.key} className={c.fmt ? "n" : undefined}>{c.label}</th>)}</tr></thead>
                  <tbody>
                    {d.filas.map((f, i) => (
                      <tr key={i} className={f.destacada ? "mon-fila-dest" : undefined}>
                        {d.columnas.map((c) => <td key={c.key} className={c.fmt ? "n" : undefined}
                          style={c.fmt ? undefined : { whiteSpace: "pre-wrap" }}>{celda(c, f[c.key])}</td>)}
                      </tr>
                    ))}
                    {d.total && (
                      <tr className="mon-fila-total">
                        {d.columnas.map((c) => <th key={c.key} scope="row" className={c.fmt ? "n" : undefined}>{celda(c, d.total[c.key])}</th>)}
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
              <Fuente rotulo={rotulo || d.fuente.split(" · ")[0]} fecha={rotulo ? d.fuente : d.fuente.split(" · ").slice(1).join(" · ")} />
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function DetalleIndicador({ k, periodo, onClose }) {
  const q = `id=${k.id}${periodo ? `&periodo=${periodo}` : ""}`;
  return <PopupDetalle titulo={`${k.nombre} · cómo se compone`} url={`/api/tablero/indicador-detalle?${q}`}
    excel={`tipo=indicador&${q}`} cifra={<> · cifra de la tarjeta: <b>{num(k.valor, k.decimales)} {k.unidad}</b></>}
    rotulo={k.nivel.rotulo} onClose={onClose} />;
}

const TITULO_BLOQUE = {
  demanda: "Composición de la demanda SCADA", curvas: "Curvas HFD del día", indisponibles: "Unidades indisponibles",
  parque: "Potencia del parque por unidad", punta: "Potencia de punta SMEC", temperaturas: "Temperatura por zona térmica",
  salud: "Salud de los datos",
};
const HORAS_BLOQUE = {
  demanda: Array.from({ length: 96 }, (_, i) => `${String(Math.floor(i / 4)).padStart(2, "0")}:${String((i % 4) * 15).padStart(2, "0")}`),
  parque: Array.from({ length: 24 }, (_, i) => `${String(i).padStart(2, "0")}:00`),
};

// Botón + pop-up de un bloque de «Operación del día» (con selector de hora en demanda y parque).
function BotonBloque({ bloque, fecha: dia, hora: hh0, etiqueta = "Ver cómo se compone" }) {
  const [abierto, setAbierto] = useState(false);
  const [hh, setHh] = useState(hh0);
  const horas = HORAS_BLOQUE[bloque];
  const q = `bloque=${bloque}${dia ? `&fecha=${dia}` : ""}${horas ? `&hora=${hh}` : ""}`;
  const extra = horas && (
    <label className="mon-fecha">Hora{" "}
      <select value={hh} onChange={(e) => setHh(e.target.value)}>{horas.map((h) => <option key={h}>{h}</option>)}</select></label>
  );
  return (
    <>
      <button type="button" className="pill-btn" onClick={() => { setHh(hh0); setAbierto(true); }}>{etiqueta}</button>
      {abierto && <PopupDetalle titulo={TITULO_BLOQUE[bloque]} url={`/api/tablero/bloque-detalle?${q}`}
        excel={`tipo=bloque&${q}`} extra={extra} onClose={() => setAbierto(false)} />}
    </>
  );
}

function BotonDetalle({ k, periodo }) {
  const [abierto, setAbierto] = useState(false);
  return (
    <>
      <button type="button" className="mon-ir mon-sin-lamina" onClick={() => setAbierto(true)}>Ver cómo se compone ›</button>
      {abierto && <DetalleIndicador k={k} periodo={periodo} onClose={() => setAbierto(false)} />}
    </>
  );
}

function PotenciaParque({ p, esHoy, fechaDia }) {
  if (!p) return null;
  const cuando = p.punta != null ? `a la hora de punta (${hora(p.instante)})` : `${esHoy ? "ahora" : "a las"} (${p.hora})`;
  return (
    <div className="mon-bloque mon-temp">
      <div className="mon-etq">Potencia del parque {cuando}</div>
      <dl className="mon-ecuacion">
        <div><dt>Potencia efectiva oficial (temperatura media)</dt><dd>{num(p.total_excel, 0)} MW</dd></div>
        <div><dt>Térmicas por la temperatura real</dt><dd>{conSigno(p.total - p.total_excel)} MW</dd></div>
        <div><dt>Unidades con Indisponibilidad Programada o Forzada (a temperatura real)</dt>
          <dd>{conSigno(-p.indisponible)} MW</dd></div>
        <div className="mon-ecuacion-total"><dt>Disponible</dt><dd>{num(p.disponible, 0)} MW</dd></div>
      </dl>
      {p.margen != null && <div className="mon-sub">Margen sobre la punta de {num(p.punta, 0)} MW: <b>{num(p.margen, 0)} MW</b></div>}
      <Fuente rotulo="Analítico · estimado"
        fecha={`${p.unidades_curva} térmicas con curva potencia–temperatura de su zona; el resto, potencia efectiva oficial. `
          + "Los MW indisponibles difieren del bloque «Unidades indisponibles», que usa la potencia oficial. "
          + "No descuenta potencia limitada ni recurso renovable real."} />
      <BotonBloque bloque="parque" fecha={fechaDia} hora={p.hora} />
    </div>
  );
}

// «−88», «+12» o «0», sin «−0» ni «−-12».
function conSigno(v) {
  const r = Math.round(v);
  return r === 0 ? "0" : `${r < 0 ? "−" : "+"}${num(Math.abs(r), 0)}`;
}

function Temperaturas({ temps, punta, fechaDia, esHoy }) {
  if (!temps || temps.length === 0) {
    return <div className="mon-bloque mon-temp"><div className="mon-etq">Temperatura por zona térmica</div>
      <p className="mon-nota">Sin lecturas de temperatura para este día.</p></div>;
  }
  const hp = punta.valor != null ? hora(punta.detalle.fecha_hora) : null;
  const consolidado = temps.every((t) => t.consolidado);
  return (
    <div className="mon-bloque mon-temp">
      <div className="mon-etq">Temperatura por zona térmica (°C)</div>
      <div className="mon-tabla-wrap mon-tabla-wrap--auto">
        <table className="mon-tabla">
          <thead>
            <tr><td />{temps.map((t) => <th key={t.zona} scope="col" className="n">{t.zona}</th>)}</tr>
          </thead>
          <tbody>
            {esHoy && (() => {
              const ult = temps.map((t) => t.valores.findLastIndex((v) => v != null));
              const comun = ult.every((i) => i === ult[0]);
              const hh = (i) => `${String(i).padStart(2, "0")}:00`;
              return <tr><th scope="row">Última lectura{comun && ` (${hh(ult[0])})`}</th>{temps.map((t, k) => (
                <td key={t.zona} className="n">{num(t.valores[ult[k]], 0)}
                  {!comun && <> <span className="mon-meta">{hh(ult[k])}</span></>}</td>))}</tr>;
            })()}
            <tr><th scope="row">{esHoy ? "Máx. hasta ahora" : "Máx. del día"}</th>{temps.map((t) => (
              <td key={t.zona} className="n">{num(t.maxima, 0)} <span className="mon-meta">{t.hora_max}</span></td>))}</tr>
            {hp && <tr><th scope="row">A la hora de punta ({hp})</th>{temps.map((t) => (
              <td key={t.zona} className="n">{num(t.a_la_punta, 0)}</td>))}</tr>}
          </tbody>
        </table>
      </div>
      <Fuente rotulo="Temperatura" fecha={`zonas térmicas (POSTDES), ${fecha(fechaDia)}${consolidado ? "" : " · sin consolidar"}`} />
      <BotonBloque bloque="temperaturas" fecha={fechaDia} />
    </div>
  );
}

function Indisponibles({ ind, esHoy }) {
  if (ind.unidades.length === 0) {
    return <p className="mon-nota">{esHoy ? "Ninguna unidad con evento abierto." : "Ninguna unidad con Indisponibilidad Programada o Forzada ese día."}</p>;
  }
  const cc = ind.unidades.filter((u) => u.estado_cc).length;
  return (
    <details className="mon-det">
      <summary>Ver cuáles ({ind.unidades.length})</summary>
      <div className="mon-tabla-wrap">
        <table className="mon-tabla">
          <thead>{esHoy
            ? <tr><th>Unidad</th><th>Central</th><th>Tipo</th><th className="n">MW</th><th>Desde</th><th>Causa</th></tr>
            : <tr><th>Unidad</th><th>Central</th><th className="n">MW</th><th className="n">Horas forzada</th><th className="n">Horas programada</th></tr>}
          </thead>
          <tbody>
            {ind.unidades.map((u) => (
              <tr key={u.unidad}>
                <td>{u.unidad}{u.estado_cc && <span className="mon-tag" title="Estado de ciclo combinado: no suma MW">CC</span>}</td>
                <td>{u.central || "-"}</td>
                {esHoy ? <>
                  <td>{u.tipo}</td>
                  <td className="n">{num(u.mw, 1)}</td>
                  <td>{u.desde_limite ? "antes del " : ""}{fecha(u.desde, true)}</td>
                  <td>{u.causa || "-"}</td>
                </> : <>
                  <td className="n">{num(u.mw, 1)}</td>
                  <td className="n">{num(u.horas_forzada, 2)}</td>
                  <td className="n">{num(u.horas_programada, 2)}</td>
                </>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mon-nota">MW = potencia efectiva oficial vigente.
        {cc > 0 && ` ${cc} estado(s) de ciclo combinado (CC): ${esHoy ? "no suman MW para no contar el bloque dos veces" : "se muestran aparte del bloque"}.`}
        {ind.sin_mw > 0 && ` ${ind.sin_mw} unidad(es) sin potencia efectiva en la tabla.`}</p>
    </details>
  );
}

function Salud({ data }) {
  const cong = data.hfd?.congeladas || [];
  const smecDias = data.smec_ultimo_dia
    ? Math.round((new Date(data.generado.slice(0, 10)) - new Date(data.smec_ultimo_dia)) / 86400000) : null;
  return (
    <div className="mon-salud" role="group" aria-label="Salud de los datos">
      <b>Salud de los datos</b>
      <span>SMEC: último día cargado {fecha(data.smec_ultimo_dia)}{smecDias != null && ` (hace ${smecDias} día${smecDias === 1 ? "" : "s"})`}</span>
      <span>HFD: {data.hfd ? `hace ${minutosDesde(data.hfd.fecha_dato, data.generado)} min` : "sin datos"}</span>
      {cong.length > 0 ? (
        <details className="mon-det mon-det--inline">
          <summary>{cong.length} señal(es) HFD sin cambio</summary>
          <ul>{cong.map((c) => <li key={c.unidad}>{c.unidad} · {c.central} · {num(c.mw, 2)} MW</li>)}</ul>
        </details>
      ) : <span>Sin señales HFD congeladas</span>}
      <BotonBloque bloque="salud" etiqueta="Ver detalle" />
    </div>
  );
}

// ───────────────────────────── Monitores ─────────────────────────────

function Fuente({ rotulo, fecha: f }) {
  return <div className="mon-fuente"><span className="mon-nivel">{rotulo}</span> · {f}</div>;
}

// Colores por tecnología (no por orden): iguales en el día de punta y en la composición.
const COLOR_TEC = [["termo", "var(--cat-termo)"], ["térm", "var(--cat-termo)"], ["hidro", "var(--cat-1)"],
  ["eól", "var(--cat-2)"], ["eol", "var(--cat-2)"], ["solar", "var(--cat-3)"], ["bioma", "var(--cat-4)"]];
const colorTec = (n) => COLOR_TEC.find(([p]) => n.toLowerCase().startsWith(p))?.[1] ?? "var(--cat-otro)";

// Indicadores con desglose en el backend (F.DETALLES); se amplía con cada tanda.
const CON_DETALLE = Object.fromEntries(["SIN-01", "SIN-02", "SIN-03", "SIN-04", "OP-01", "OP-03F", "OP-03P", "OP-21", "OP-28", "RF-01", "RF-02", "RF-03"].map((i) => [i, 1]));

// Línea para niveles (MW, %), columnas para cantidades que se acumulan en el mes (MWh, h, fallas…).
const EN_LINEA = new Set(["MW", "%"]);

function opcionesTendencia(k, alto, mini) {
  const linea = EN_LINEA.has(k.unidad);
  const n = k.tendencia.length;
  const vals = k.tendencia.map((t) => t.valor).filter((v) => v != null);
  const desc = `${k.nombre}, ${k.tendencia[0].etiqueta} a ${k.tendencia[n - 1].etiqueta}: mínimo `
    + `${num(Math.min(...vals), k.decimales)}, máximo ${num(Math.max(...vals), k.decimales)} ${k.unidad}. `
    + `${k.nivel.rotulo}, ${fechaDato(k)}.`;
  return {
    chart: { type: linea ? "line" : "column", height: alto },
    xAxis: {
      categories: k.tendencia.map((t) => t.etiqueta),
      // «nov-2025» → «nov»: el rango con años va debajo del gráfico.
      labels: { enabled: !mini, autoRotation: false, style: { textOverflow: "none" }, formatter() { return String(this.value).slice(0, 3); } },
    },
    yAxis: {
      min: linea ? undefined : 0, tickAmount: mini ? undefined : 4, gridLineWidth: mini ? 0 : 1,
      labels: { enabled: !mini, formatter() { return num(this.value, 0); } },
    },
    tooltip: {
      formatter() {
        return `<b>${this.point.category}</b><br/>${num(this.y, k.decimales)} ${k.unidad}`
          + (k.tendencia[this.point.index]?.calidad === "parcial" ? " (parcial)" : "");
      },
    },
    plotOptions: {
      series: { connectNulls: false, states: { inactive: { opacity: 1 } } },
      column: { color: "var(--chart-bar)", borderWidth: 0, borderRadius: 3, pointPadding: 0.12, groupPadding: 0.08 },
      line: { color: "var(--chart-line)", lineWidth: 2, marker: { enabled: false } },
    },
    series: [{
      name: k.nombre,
      data: k.tendencia.map((t, i) => {
        if (i < n - 1 || t.valor == null) return t.valor;
        const parcial = t.calidad === "parcial";
        return linea
          ? { y: t.valor, marker: { enabled: true, radius: 4, lineWidth: 2, lineColor: "var(--chart-line)", fillColor: parcial ? "var(--panel)" : "var(--chart-line)" } }
          : { y: t.valor, color: parcial ? "var(--chart-bar-parcial)" : "var(--chart-line)" };
      }),
    }],
    accessibility: { description: desc, keyboardNavigation: { enabled: !mini } },
    exporting: {
      enabled: !mini,
      filename: `${k.id}-${k.tendencia[n - 1].etiqueta}`,
      chartOptions: { title: { text: `${k.nombre} (${k.unidad})` }, caption: { text: `${k.nivel.rotulo} · ${fechaDato(k)}` } },
    },
  };
}

function Tendencia({ k, alto, mini }) {
  const opciones = useMemo(() => (k.tendencia.some((t) => t.valor != null) ? opcionesTendencia(k, alto, mini) : null),
    [k, alto, mini]);
  if (!opciones) return <p className="mon-nota">Sin datos en los {k.tendencia.length} meses.</p>;
  return (
    <>
      <Suspense fallback={<div className="mon-graf" style={{ height: alto }} />}>
        <HChart options={opciones} className="mon-graf" />
      </Suspense>
      {!mini && <div className="mon-meta">{k.tendencia[0].etiqueta} a {k.tendencia[k.tendencia.length - 1].etiqueta}</div>}
    </>
  );
}

// «mes anterior (sep-2026)» → «sep-2026»; la etiqueta completa queda en el title.
const corta = (et) => et.match(/\(([^)]+)\)/)?.[1] ?? et;

function Chips({ k }) {
  return (
    <ul className="mon-chips">
      {k.comparaciones.map((c) => {
        if (c.delta == null) {
          return <li key={c.etiqueta} className="mon-chip mon-chip--neutro">
            Sin comparación con {corta(c.etiqueta)}: {c.valor == null ? "sin dato" : "el valor anterior es 0"}</li>;
        }
        const flecha = c.delta > 0 ? "▲" : c.delta < 0 ? "▼" : "=";
        const delta = k.comparar === "puntos" ? `${num(Math.abs(c.delta), 2)} pp` : `${num(Math.abs(c.delta), 1)} %`;
        const tipo = c.mejor === true ? "mejor" : c.mejor === false ? "peor" : "neutro";
        const lectura = { mejor: "mejora", peor: "empeora", neutro: c.delta > 0 ? "sube" : c.delta < 0 ? "baja" : "igual" }[tipo];
        const anterior = `${num(c.valor, k.decimales)} ${k.unidad}`;
        return (
          <li key={c.etiqueta} className={`mon-chip mon-chip--${tipo}`} title={`${c.etiqueta}: ${anterior}`}>
            <span aria-hidden="true">{flecha}</span><span className="sr-only">{lectura}</span> {delta} vs {corta(c.etiqueta)}
            <span className="sr-only"> ({c.etiqueta}: {anterior})</span>
          </li>
        );
      })}
    </ul>
  );
}

function Semaforo({ s }) {
  if (!s) return <div className="mon-meta-def">Meta por definir</div>;
  const txt = { verde: "En meta", ambar: "Cerca de la meta", rojo: "Fuera de meta" }[s.estado];
  return <div className={`mon-sem mon-sem--${s.estado}`}>{txt} · meta {s.meta}</div>;
}

// Valor sin redondear (D-K: la tarjeta redondea): kW/kWh de SMEC o el número tal cual.
const exacto = (k) => (k.valor == null ? null
  : k.detalle?.kw != null ? `${num(k.detalle.kw, 2)} kW`
    : k.detalle?.kwh != null ? `${num(k.detalle.kwh, 2)} kWh`
      : `${new Intl.NumberFormat("es-BO", { maximumFractionDigits: 6 }).format(k.valor)} ${k.unidad}`);

function Cifra({ k, className, children }) {
  if (k.valor == null) return <span className={className}>Sin dato</span>;
  const ex = exacto(k);
  return (
    <span className={className} title={`Valor exacto: ${ex}`} tabIndex={0}>
      {children}<span className="sr-only"> (valor exacto: {ex})</span>
    </span>
  );
}

const fechaDato = (k) => (fecha(k.fecha_dato, true) === "-" ? "sin dato en el periodo" : `dato al ${fecha(k.fecha_dato, true)}`);

function ComoSeCalcula({ k }) {
  return (
    <details className="mon-det mon-sin-lamina">
      <summary>Cómo se calcula</summary>
      <p className="mon-nota">{k.descripcion}</p>
      <p className="mon-nota">Fuente: {k.fuente}</p>
    </details>
  );
}

function Composicion({ mix }) {
  const filas = Object.entries(mix).filter(([, p]) => p > 0).sort((a, b) => b[1] - a[1]);
  if (filas.length === 0) return null;
  const txt = filas.map(([t, p]) => `${t} ${num(p, 1)} %`).join(", ");
  return (
    <div className="mon-mix">
      <div className="mon-mix-barra" role="img" aria-label={`Composición de la energía inyectada: ${txt}`}>
        {filas.map(([t, p]) => <span key={t} style={{ width: `${p}%`, background: colorTec(t) }} />)}
      </div>
      <ul className="mon-mix-ley" aria-hidden="true">
        {filas.map(([t, p]) => (
          <li key={t}><span className="mon-mix-sw" style={{ background: colorTec(t) }} />{t} {num(p, 1)} %</li>
        ))}
      </ul>
    </div>
  );
}

function Principal({ m, irA, periodo }) {
  const k = m.principal;
  const modulo = useContext(ShellContext).modulos.find((x) => x.id === m.modulo);
  const h = k.maximo_historico;
  const esMaximo = h && k.valor != null && Math.abs(k.valor - h.valor) < 1e-6;
  return (
    <article className="mon-card" aria-labelledby={`mon-${m.dominio}`}>
      <h2 id={`mon-${m.dominio}`} className="mon-dom">{m.nombre}</h2>
      <h3 className="mon-ind" title={k.descripcion}>{k.nombre}</h3>
      <div className="mon-cifra mon-cifra--hero">
        <Cifra k={k}>{num(k.valor, k.decimales)} <span className="mon-unidad">{k.unidad}</span></Cifra>
        {k.calidad === "parcial" && <span className="mon-tag mon-tag--warn">parcial</span>}
      </div>
      {k.detalle?.fecha_hora && <div className="mon-sub">el {fecha(k.detalle.fecha_hora, true)}</div>}
      {h && (
        <div className={`mon-hist ${esMaximo ? "mon-hist--nuevo" : ""}`}>
          {esMaximo ? "Nuevo máximo histórico" : "Máximo histórico"}: <b>{num(h.valor, k.decimales)} {k.unidad}</b>
          {" "}el {fecha(h.fecha_hora, true)} <span className="mon-meta">(serie desde {fecha(h.desde)})</span>
        </div>
      )}
      <Chips k={k} />
      <Tendencia k={k} alto={150} />
      <Semaforo s={k.semaforo} />
      {k.nota && <p className="mon-nota mon-nota--aviso">{k.nota}</p>}
      <Fuente rotulo={k.nivel.rotulo} fecha={fechaDato(k)} />
      <ComoSeCalcula k={k} />
      {k.id in CON_DETALLE && <BotonDetalle k={k} periodo={periodo} />}
      {modulo && (
        <button type="button" className="mon-ir mon-sin-lamina" onClick={() => irA(m.modulo)}>
          Ver el detalle en {modulo.label} ›</button>
      )}
    </article>
  );
}

function Secundaria({ k, principal, periodo }) {
  // D-22: pastilla de nivel y fecha sólo si difieren de los de la cifra principal.
  const distinto = k.nivel.id !== principal.nivel.id
    || (principal.fecha_dato != null && k.fecha_dato !== principal.fecha_dato);
  const mix = k.valor != null && k.detalle?.por_tecnologia;
  return (
    <div className="mon-sec">
      <div className="mon-sec-fila">
        <h3 className="mon-sec-nombre" title={k.descripcion}>{k.nombre}</h3>
        <span className="mon-sec-valor">
          <Cifra k={k}>{num(k.valor, k.decimales)} <span className="mon-unidad">{k.unidad}</span></Cifra>
          {k.calidad === "parcial" && <span className="mon-tag mon-tag--warn">parcial</span>}</span>
      </div>
      {distinto && <span className="mon-tag">{k.nivel.rotulo} · {fechaDato(k)}</span>}
      <Chips k={k} />
      {mix ? <Composicion mix={mix} /> : <Tendencia k={k} alto={70} mini />}
      {k.nota && <p className="mon-nota">{k.nota}</p>}
      <ComoSeCalcula k={k} />
      {k.id in CON_DETALLE && <BotonDetalle k={k} periodo={periodo} />}
    </div>
  );
}

function Secundarios({ m, ancho, periodo }) {
  return (
    <article className={`mon-card${ancho ? " mon-span2" : ""}`} aria-labelledby={`mon-sec-${m.dominio}`}>
      <h2 id={`mon-sec-${m.dominio}`} className="mon-dom">{m.nombre} · más indicadores</h2>
      <div className="mon-secs">
        {m.secundarios.map((k) => <Secundaria key={k.id} k={k} principal={m.principal} periodo={periodo} />)}
      </div>
    </article>
  );
}

// Índice del intervalo de 15 min de una hora «hh:mm».
const intervalo = (iso) => { const [h, mi] = hora(iso).split(":").map(Number); return h * 4 + Math.floor(mi / 15); };

const ETIQUETA = { enabled: true, allowOverlap: true, backgroundColor: "var(--panel)", color: "var(--ink)", borderRadius: 4, padding: 4,
  style: { textOutline: "none", fontWeight: "600" } };

function opcionesDia(d) {
  const hfd = d.hfd;
  const smec = d.dia_smec === d.fecha && d.punta.valor != null ? d.punta : null;
  const imax = intervalo(hfd.maxima.hora);
  const series = hfd.generacion.map((g) => ({ name: g.nombre, data: g.valores, color: colorTec(g.nombre) }));
  series.push({
    type: "line", name: "Demanda SCADA", data: hfd.demanda.map((v, i) => (i === imax
      ? { y: v, marker: { enabled: true, radius: 5, fillColor: "var(--panel)", lineColor: "var(--chart-ink)", lineWidth: 2 },
          dataLabels: { ...ETIQUETA, format: `Máx. demanda SCADA ${num(v, 0)} MW` } }
      : v)),
    color: "var(--chart-ink)", lineWidth: 2, stacking: undefined, zIndex: 5, marker: { enabled: false },
  });
  if (smec) {
    const data = Array(hfd.etiquetas.length).fill(null);
    data[intervalo(smec.detalle.fecha_hora)] = smec.valor;
    series.push({
      type: "scatter", name: "Punta SMEC", data, color: "var(--chart-punta)", zIndex: 6, stacking: undefined,
      marker: { symbol: "square", radius: 6, lineColor: "var(--chart-ink)", lineWidth: 2 },
      dataLabels: { ...ETIQUETA, align: "right", x: -12, y: 24, format: `Punta SMEC ${num(smec.valor, 0)} MW` },
    });
  }
  return {
    chart: { type: "area", height: 340 },
    legend: { enabled: true, align: "left" },
    xAxis: { categories: hfd.etiquetas, tickInterval: 16 },
    yAxis: { min: 0, labels: { formatter() { return num(this.value, 0); } } },
    tooltip: {
      shared: true,
      formatter() {
        const gen = this.points.filter((p) => p.series.type === "area");
        const total = gen.reduce((s, p) => s + (p.y || 0), 0);
        return `<b>${this.points[0].point.category}</b><br/>`
          + this.points.map((p) => `<span style="color:${p.color}">●</span> ${p.series.name}: <b>${num(p.y, 0)} MW</b>`).join("<br/>")
          + (gen.length ? `<br/>Generación en bornes: <b>${num(total, 0)} MW</b>` : "");
      },
    },
    plotOptions: {
      area: { stacking: "normal", lineWidth: 0, fillOpacity: 0.85, marker: { enabled: false } },
      series: { states: { inactive: { opacity: 1 } } },
    },
    series,
    accessibility: {
      description: `Generación por fuente en bornes (HFD, área apilada) y demanda SCADA del ${fecha(d.fecha)}; `
        + `máxima de demanda SCADA ${num(hfd.maxima.mw, 0)} MW a las ${hora(hfd.maxima.hora)}`
        + (smec ? `; punta SMEC ${num(smec.valor, 0)} MW a las ${hora(smec.detalle.fecha_hora)}.` : "."),
    },
    exporting: {
      filename: `dia-punta-${d.fecha}`,
      chartOptions: {
        title: { text: `Día de la potencia de punta · ${fecha(d.fecha)} (MW)` },
        caption: { text: "HFD operativo (SCADA, 15 min) · Punta SMEC: medición comercial oficial" },
      },
    },
  };
}

function DiaPunta({ k, ancho }) {
  const dia = k.detalle?.fecha_hora?.slice(0, 10);
  const [d, setD] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => {
    if (!dia) return undefined;
    let vivo = true;
    setD(null); setError(null);
    getJson(`/api/tablero/dia?fecha=${dia}`)
      .then((x) => { if (vivo) setD(x); })
      .catch((e) => { if (vivo) setError(e.message); });
    return () => { vivo = false; };
  }, [dia]);
  const opciones = useMemo(() => (d?.hfd ? opcionesDia(d) : null), [d]);
  const smec = d && d.dia_smec === d.fecha && d.punta.valor != null ? d.punta : null;
  return (
    <article className={`mon-card${ancho ? " mon-span2" : ""}`} aria-labelledby="mon-punta-t" aria-busy={!d && !error}>
      <h2 id="mon-punta-t" className="mon-dom">Día de la potencia de punta · {fecha(dia)}</h2>
      {error && <div className="error-box" role="alert">No se pudo cargar el día: {error}</div>}
      {!d && !error && <div className="results-state"><span className="spinner" /> Cargando el día…</div>}
      {d && (
        <>
          <div className="mon-maximas">
            <div className="mon-maxima">
              <span className="mon-etq">Demanda máxima SCADA</span>
              {d.hfd ? <span className="mon-maxima-v">{num(d.hfd.maxima.mw, 0)} <span className="mon-unidad">MW</span>
                <span className="mon-maxima-h"> a las {hora(d.hfd.maxima.hora)}</span></span>
                : <span className="mon-nota">HFD sin datos para este día.</span>}
              <Fuente rotulo="HFD operativo" fecha="SCADA, demanda del SIN cada 15 min" />
              {d.hfd && <BotonBloque bloque="demanda" fecha={d.fecha} hora={hora(d.hfd.maxima.hora)} />}
            </div>
            <div className="mon-maxima">
              <span className="mon-etq">Potencia de punta SMEC</span>
              {smec ? <span className="mon-maxima-v"><Cifra k={{ ...smec, unidad: "MW" }}>{num(smec.valor, 0)} <span className="mon-unidad">MW</span></Cifra>
                <span className="mon-maxima-h"> a las {hora(smec.detalle.fecha_hora)}</span></span>
                : <span className="mon-nota">SMEC todavía no tiene este día.</span>}
              <Fuente rotulo="SMEC oficial" fecha="medición comercial (retiros)" />
              {smec && <BotonBloque bloque="punta" fecha={d.dia_smec} />}
            </div>
          </div>
          {opciones && (
            <Suspense fallback={<div className="mon-graf" style={{ height: 340 }} />}>
              <HChart options={opciones} className="mon-graf" />
            </Suspense>
          )}
          {d.hfd && <p className="mon-nota">Áreas: generación por fuente en bornes (HFD, sin Exportación). Son dos mediciones distintas: el SCADA no reemplaza a la medición comercial.</p>}
        </>
      )}
    </article>
  );
}

function Periodo({ periodo, setPeriodo, etiqueta }) {
  return (
    <div className="mon-periodo" role="group" aria-label="Periodo">
      <span className="mon-etq">Periodo</span>
      {PERIODOS.map((p) => (
        <button key={p.id} type="button" className="mon-seg" aria-pressed={periodo === p.id}
          onClick={() => setPeriodo(p.id)}>{p.label}</button>
      ))}
      {etiqueta && <span className="mon-meta">{etiqueta}</span>}
    </div>
  );
}

export default function MonitoresModule() {
  const sh = useContext(ShellContext);
  const [periodo, setPeriodo] = useState("");
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [cargando, setCargando] = useState(false);
  const [exportando, setExportando] = useState(false);
  const lamina = useRef(null);

  useEffect(() => {
    let vivo = true;
    setCargando(true);
    getJson(`/api/tablero/inicio${periodo ? `?periodo=${periodo}` : ""}`)
      .then((d) => { if (vivo) { setData(d); setError(null); } })
      .catch((e) => { if (vivo) setError(e.message); })
      .finally(() => { if (vivo) setCargando(false); });
    return () => { vivo = false; };
  }, [periodo]);

  const descargarLamina = async () => {
    setExportando(true);
    // html-to-image copia cada <svg> entero (el filtro no entra): los menús de Highcharts se ocultan en el DOM.
    const menus = [...lamina.current.querySelectorAll(".highcharts-contextbutton")];
    menus.forEach((m) => m.setAttribute("visibility", "hidden"));
    try {
      const { toPng } = await import("html-to-image");
      // La lámina sale siempre en tema claro, aunque la pantalla esté en oscuro.
      const url = await conTemaClaro(() => toPng(lamina.current, {
        pixelRatio: 2, backgroundColor: getComputedStyle(document.documentElement).getPropertyValue("--page-bg").trim(),
        filter: (n) => !n.classList?.contains("mon-sin-lamina"),
      }));
      const a = document.createElement("a");
      a.href = url;
      a.download = `monitores-${data.periodo.etiqueta}.png`;
      a.click();
    } catch (e) {
      setError(`No se pudo generar la lámina: ${e.message}`);
    } finally {
      menus.forEach((m) => m.removeAttribute("visibility"));
      setExportando(false);
    }
  };

  const niveles = data?.niveles || [];
  const punta = data?.monitores.find((m) => m.principal.detalle?.fecha_hora)?.principal;
  // Segunda fila en grilla de 3: alterna tarjetas anchas (2 columnas) y angostas.
  const fila = data ? [
    ...(punta ? [(ancho) => <DiaPunta key="punta" k={punta} ancho={ancho} />] : []),
    ...data.monitores.filter((m) => m.secundarios.length > 0)
      .map((m) => (ancho) => <Secundarios key={m.dominio} m={m} ancho={ancho} periodo={periodo} />),
  ] : [];
  return (
    <div className="layout">
      <Rail grupos={[]} reports={[]} activeId={null} onPick={() => {}} />
      <main className="content mon-content">
        <div className="mon-top">
          <h1 className="mon-titulo">Monitores del SIN</h1>
          <button type="button" className="pill-btn" onClick={descargarLamina} disabled={!data || exportando}>
            {exportando ? "Generando lámina…" : "Descargar lámina PNG de los indicadores"}</button>
        </div>
        <Periodo periodo={periodo} setPeriodo={setPeriodo} etiqueta={data?.periodo.etiqueta} />
        {data?.metas_cargadas === 0 && (
          <p className="mon-nota">Las metas se cargan a medida que las gerencias las aprueban.</p>
        )}
        {error && <div className="error-box" role="alert">{error}</div>}
        {cargando && !data && <div className="results-state"><span className="spinner" /> Calculando indicadores…</div>}
        {data && (
          <div ref={lamina} className={`mon-lamina ${cargando ? "mon-lamina--cargando" : ""}`} aria-busy={cargando}>
            <h2 className="mon-lamina-tit">Indicadores de {data.periodo.etiqueta}</h2>
            <div className="mon-filas">
              {data.monitores.map((m) => <Principal key={m.dominio} m={m} irA={sh.setModulo} periodo={periodo} />)}
            </div>
            <div className="mon-filas">{fila.map((f, i) => f(i % 2 === 0))}</div>
            {niveles.length > 0 && (
              <footer className="mon-niveles">
                {niveles.map((n) => (
                  <span key={n.id}><span className="mon-nivel">{n.rotulo}</span> {n.descripcion}</span>
                ))}
                <span>Cifras redondeadas; el valor exacto aparece al pasar el mouse o enfocar la cifra.</span>
              </footer>
            )}
          </div>
        )}
        <Dia />
      </main>
    </div>
  );
}
