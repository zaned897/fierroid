import { useState } from "react";
import usePanelResource from "./usePanelResource.js";
import { capturedLabel } from "./readings.js";
import "./resumen-hato.css";

function Resultado({ path, session, onExpired, onAbrir }) {
  const { data, error, busy, refresh } = usePanelResource(path, session, onExpired);
  return <>
    {error && <div role="alert"><p className="error">No se pudo actualizar el resumen. {error}</p><button type="button" onClick={refresh} disabled={busy}>Reintentar</button></div>}
    {!data && !error && <p role="status">Consultando todo el periodo…</p>}
    {data && <>
      {error && <p>Mostrando la última consulta disponible.</p>}
      <p className="muted">Organización: <strong>{data.org}</strong> · Periodo: {data.desde ? capturedLabel(data.desde) : "desde el inicio"} — {data.hasta ? capturedLabel(data.hasta) : "hasta el corte"}</p>
      <p className="muted">Corte de la consulta: <time dateTime={data.corte}>{capturedLabel(data.corte)}</time></p>
      {data.incluye_pruebas && <p className="dashboard-warning" role="status">Este resumen incluye pesajes de prueba.</p>}
      {!data.lecturas ? <p className="dashboard-empty">Sin capturas en este periodo con estos filtros.</p> : <>
        <dl className="hato-metricas">
          <div><dt>Animales con lecturas</dt><dd>{data.animales_con_lecturas}</dd></div>
          <div><dt>Capturas en el periodo</dt><dd>{data.lecturas}</dd></div>
          <div><dt>Última captura</dt><dd>{data.ultima_captura?.tag_id || "Sin identificación"}</dd><small>{capturedLabel(data.ultima_captura?.captured_at)}</small></div>
        </dl>
        <h3>Variación por animal</h3>
        <ul className="hato-animales">{data.animales.map((animal) => <li key={animal.tag_id}>
          <button type="button" onClick={() => onAbrir({ org: data.org, tag_id: animal.tag_id })}>
            <span><strong>{animal.tag_id}</strong><small>{animal.ultimo ? `Último peso estable: ${animal.ultimo.weight_kg} kg · ${capturedLabel(animal.ultimo.captured_at)}` : "Sin peso estable válido"}</small></span>
            <span><strong>{animal.variacion_kg == null ? "Faltan dos pesos válidos" : `${animal.variacion_kg > 0 ? "+" : ""}${animal.variacion_kg} kg`}</strong><small>Abrir ficha →</small></span>
          </button>
        </li>)}</ul>
      </>}
      <p className="muted">{data.regla} El alcance corresponde a las capturas registradas; no indica la propiedad actual del animal.</p>
    </>}
  </>;
}

function Filtros({ org, session, onExpired, onAbrir }) {
  const [consulta, setConsulta] = useState({ path: `/v1/hato/resumen?${new URLSearchParams({ org })}`, version: 0 });
  function consultar(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const params = new URLSearchParams({ org, incluir_pruebas: String(form.has("pruebas")) });
    for (const name of ["desde", "hasta"]) {
      const value = form.get(name);
      if (value) params.set(name, new Date(`${value}T${name === "desde" ? "00:00:00.000" : "23:59:59.999"}`).toISOString());
    }
    setConsulta((previous) => ({ path: `/v1/hato/resumen?${params}`, version: previous.version + 1 }));
  }
  return <>
    <form className="hato-filtros" aria-label="Periodo del resumen" onSubmit={consultar}>
      <label>Desde<input type="date" name="desde" /></label>
      <label>Hasta<input type="date" name="hasta" /></label>
      <label className="hato-check"><input type="checkbox" name="pruebas" />Incluir pesajes de prueba</label>
      <button type="submit">Consultar resumen</button>
    </form>
    <p className="muted">Fechas según la zona horaria de este dispositivo. Sin fechas se consulta todo el historial.</p>
    <Resultado key={`${consulta.path}:${consulta.version}`} path={consulta.path} session={session} onExpired={onExpired} onAbrir={onAbrir} />
  </>;
}

function ElegirOrganizacion(props) {
  const { data, error } = usePanelResource("/v1/orgs", props.session, props.onExpired, 0);
  const [org, setOrg] = useState("");
  return <>
    <label>Organización del resumen<select value={org} onChange={(event) => setOrg(event.target.value)}><option value="">Elige una organización</option>{(data?.orgs || []).map((o) => <option key={o.slug} value={o.slug}>{o.name}</option>)}</select></label>
    {error && <p className="error" role="alert">{error}</p>}
    {org && <Filtros key={org} {...props} org={org} />}
  </>;
}

export default function ResumenHato(props) {
  const org = props.session.demo ? props.session.user?.demo_org : props.session.user?.org;
  return <section className="panel resumen-hato" aria-label="Resumen del hato">
    <h2>Resumen del hato</h2>
    <p>Todo el periodo en una consulta, aunque el listado de pesajes muestre solo una página.</p>
    {props.session.user?.is_superuser && !props.session.demo ? <ElegirOrganizacion {...props} /> : org ? <Filtros key={org} {...props} org={org} /> : <p>No hay una organización asignada para consultar.</p>}
  </section>;
}
