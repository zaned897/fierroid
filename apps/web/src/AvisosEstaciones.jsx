import { useEffect, useRef, useState } from "react";
import { apiFetch } from "./auth.js";
import usePanelResource from "./usePanelResource.js";
import "./avisos-estaciones.css";

function Formulario({ initial, path, session, onExpired, onSaved }) {
  const [enabled, setEnabled] = useState(initial.enabled);
  const [minutes, setMinutes] = useState(initial.silence_minutes);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const request = useRef(null);
  useEffect(() => () => { request.current?.abort(); request.current = null; }, []);
  async function guardar(event) {
    event.preventDefault();
    if (request.current) return;
    const controller = new AbortController();
    request.current = controller;
    const timeout = setTimeout(() => controller.abort(), 15000);
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const data = await apiFetch(path, { session, method: "PUT", signal: controller.signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled, silence_minutes: Number(minutes) }) });
      if (request.current !== controller) return;
      setEnabled(data.enabled);
      setMessage(data.enabled ? "Avisos por correo activados." : "Avisos por correo desactivados.");
      onSaved();
    } catch (err) {
      if (request.current !== controller) return;
      if (err.unauthorized) onExpired();
      else setError(err.name === "AbortError" ? "No se pudo confirmar el cambio. Vuelve a intentar." : err.message);
    } finally {
      clearTimeout(timeout);
      if (request.current === controller) { request.current = null; setBusy(false); }
    }
  }
  return <form className="avisos-form" aria-label="Preferencias de avisos" onSubmit={guardar}>
    <p>Organización: <strong>{initial.org}</strong>. Destinatario: <strong>{initial.email}</strong>.</p>
    <p>Te avisaremos una vez por episodio de silencio, aunque cierres la página.</p>
    {!initial.available && <p role="status">{initial.demo ? "El rancho demo no envía avisos por correo." : "El servicio de correo aún no está disponible. Contacta al administrador para activarlo."}</p>}
    <label className="avisos-check"><input type="checkbox" name="enabled" checked={enabled} disabled={busy || (!initial.available && !enabled)} onChange={(event) => setEnabled(event.target.checked)} />Recibir avisos por correo</label>
    <label>Marcar Sin reporte después de (minutos)<input name="silence_minutes" type="number" min="1" max="1440" required value={minutes} onChange={(event) => setMinutes(event.target.value)} disabled={busy} /></label>
    <p className="muted">Entre 1 y 1440 minutos. El mismo umbral se aplica al estado que ves en la página.</p>
    <button type="submit" disabled={busy}>{busy ? "Guardando…" : "Guardar avisos"}</button>
    {message && <p role="status">{message}</p>}
    {error && <p className="error" role="alert">No se pudieron guardar los avisos. {error}</p>}
  </form>;
}

export default function AvisosEstaciones({ org, ...props }) {
  const path = `/v1/station-alerts/preferences?${new URLSearchParams({ org })}`;
  const { data, error, refresh, busy } = usePanelResource(path, props.session, props.onExpired, 0);
  return <section className="panel" aria-label="Avisos por correo">
    <h2>Avisos por correo</h2>
    {!data && !error && <p role="status">Cargando preferencias…</p>}
    {error && <div role="alert"><p className="error">No se pudieron consultar los avisos. {error}</p><button type="button" disabled={busy} onClick={refresh}>Reintentar</button></div>}
    {data && <Formulario key={`${data.org}:${data.email}`} {...props} initial={data} path={path} />}
  </section>;
}
