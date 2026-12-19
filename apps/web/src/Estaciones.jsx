import { useState } from "react";
import usePanelResource from "./usePanelResource.js";
import AvisosEstaciones from "./AvisosEstaciones.jsx";
import { capturedLabel } from "./readings.js";
import { SIN_REPORTE_MIN, silentStations, stationStatus } from "./stations.js";
import "./funciones-panel.css";

const ETIQUETA = { reportando: "Reportando", "sin-reporte": "Sin reporte" };

function Equipos({ session, onExpired, org }) {
  const { data, error, busy, refresh } = usePanelResource(`/v1/devices?${new URLSearchParams({ org })}`, session, onExpired);
  const minutes = data?.silence_minutes ?? SIN_REPORTE_MIN;
  const now = Date.parse(data?.checked_at) || Date.now();
  return <><section className="panel" aria-label="Estaciones">
    <div className="row dashboard-card-heading"><h2>Equipos registrados</h2><button type="button" onClick={refresh} disabled={busy}>{busy ? "Actualizando…" : "Actualizar"}</button></div>
    <p className="muted">Último reporte recibido de cada equipo. No confirma que siga conectado. "Sin reporte" significa más de {minutes} minutos sin noticias.</p>
    {error && <p className="error" role="alert">No se pudieron actualizar las estaciones. {error}</p>}
    {!data && !error && <p role="status">Cargando estaciones…</p>}
    {data?.devices?.length === 0 && <p className="dashboard-empty">Aún no hay reportes de estaciones.</p>}
    <ul className="dashboard-devices">{(data?.devices || []).map((device) => {
      const status = stationStatus(device, now, minutes);
      return <li key={device.device_id}>
        <div className="row estacion-cabeza"><h3>{device.device_id}</h3><span className={`estacion-estado ${status || ""}`}>{ETIQUETA[status] || "Sin fecha de reporte válida"}</span></div>
        <dl><div><dt>Último reporte</dt><dd>{capturedLabel(device.last_seen)}</dd></div><div><dt>Por enviar, en su último reporte</dt><dd>{device.pending_count ?? "Sin información"}</dd></div><div><dt>Versión del agente</dt><dd>{device.agent_version || "Sin información"}</dd></div></dl>
      </li>;
    })}</ul>
  </section><AvisosEstaciones org={org} session={session} onExpired={onExpired} onSaved={refresh} /></>;
}

function ElegirOrganizacion(props) {
  const { data, error } = usePanelResource("/v1/orgs", props.session, props.onExpired, 0);
  const [org, setOrg] = useState("");
  return <>
    <label className="estaciones-org">Organización de las estaciones<select value={org} onChange={(event) => setOrg(event.target.value)}><option value="">Elige una organización</option>{(data?.orgs || []).map((o) => <option key={o.slug} value={o.slug}>{o.name}</option>)}</select></label>
    {error && <p className="error" role="alert">{error}</p>}
    {org && <Equipos key={org} {...props} org={org} />}
  </>;
}

export default function Estaciones(props) {
  const org = props.session.demo ? props.session.user?.demo_org : props.session.user?.org;
  if (props.session.user?.is_superuser && !props.session.demo) return <ElegirOrganizacion {...props} />;
  return org ? <Equipos key={org} {...props} org={org} /> : <p>No hay una organización asignada para consultar.</p>;
}

/** Aviso en el panel cuando una estación deja de reportar (#98). Sus pesajes siguen guardados en el equipo. */
export function AvisoEstaciones({ session, onExpired, onVer }) {
  const { data } = usePanelResource("/v1/devices", session, onExpired, 60000);
  const minutes = data?.silence_minutes ?? SIN_REPORTE_MIN;
  const silent = silentStations(data?.devices, Date.parse(data?.checked_at) || Date.now(), minutes);
  if (silent.length === 0) return null;
  return <div className="panel aviso-estaciones" role="status">
    <strong>{silent.length === 1 ? `${silent[0].device_id} no reporta` : `${silent.length} estaciones no reportan`} desde hace más de {minutes} minutos.</strong>
    <p>No conocemos la causa del silencio. Revisa la luz o la señal del equipo.</p>
    <button type="button" className="dashboard-text-button" onClick={onVer}>Ver estaciones →</button>
  </div>;
}
