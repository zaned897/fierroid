import { useEffect, useRef } from "react";
import Marca from "./Marca.jsx";
import { CowIcon } from "./icons/cows.jsx";

const sections = [
  ["pesajes", "Pesajes"],
  ["animales", "Animales"],
  ["dinero", "Dinero"],
  ["diario", "Diario"],
  ["asistente", "Pregúntale"],
  ["estaciones", "Estaciones"],
  ["historial", "Historial"],
  ["admin", "Administración"],
];

export function PanelIcon({ name }) {
  if (name === "animales") return <CowIcon size={24} />;
  const paths = {
    pesajes: "M12 3v18M5 21h14M3 7h18M6 7l-4 9h8L6 7Zm12 0-4 9h8l-4-9Z",
    dinero: "M3 6h18v12H3V6Zm9 3a3 3 0 1 0 0 6 3 3 0 0 0 0-6ZM6 9v.01M18 15v.01",
    asistente: "M21 14a2 2 0 0 1-2 2H8l-5 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v9Z",
    estaciones: "M5 3v18M19 3v18M2 7h20M2 12h20M2 17h20",
    historial: "M6 3h8l4 4v14H6V3Zm8 0v5h4M9 12h6M9 16h6",
    diario: "M4 4h7a3 3 0 0 1 3 3v14a4 4 0 0 0-4-2H4V4Zm10 3a3 3 0 0 1 3-3h4v15h-3a4 4 0 0 0-4 2M7 8h3M7 12h3",
    admin: "M4 7h16M4 17h16M8 4v6M16 14v6",
    cuenta: "M4 21v-3a8 8 0 0 1 16 0v3M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z",
    salir: "M10 4H4v16h6M8 12h13M16 7l5 5-5 5",
  };
  return <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name] || paths.cuenta} /></svg>;
}

/**
 * Aviso del rancho demo. Encendido es imposible de pasar por alto: los datos
 * de demostración nunca deben confundirse con lo que mandan las básculas.
 */
function AvisoDemo({ demo }) {
  if (!demo) return null;
  return demo.activo ? (
    <div className="dashboard-demo is-on" role="status">
      <p><strong>Datos de demostración.</strong> Lo que ves es un rancho de ejemplo, no lo que mandan tus básculas.</p>
      <button type="button" onClick={demo.onCambiar}>Ver mis datos reales</button>
    </div>
  ) : (
    <div className="dashboard-demo">
      <p>Estás viendo tus datos reales.</p>
      <button type="button" onClick={demo.onCambiar}>Ver datos de demostración</button>
    </div>
  );
}

export default function Dashboard({ user, demo = null, vista, onVista, onSalir, children }) {
  const heading = useRef(null);
  const previousView = useRef(vista);
  useEffect(() => {
    if (previousView.current !== vista) {
      heading.current?.focus({ preventScroll: true });
      window.scrollTo({ top: 0 });
      previousView.current = vista;
    }
  }, [vista]);
  const available = sections.filter(([id]) => id !== "admin" || user.is_superuser);
  const title = sections.find(([id]) => id === vista)?.[1] || "Pesajes";
  const context = demo?.activo
    ? `${demo.org} (demostración)`
    : user.is_superuser ? "Todas las organizaciones" : user.org || "Sin organización";
  return (
    <div className="dashboard">
      <a className="dashboard-skip" href="#panel-contenido">Saltar al contenido</a>
      <aside className="dashboard-sidebar">
        <div className="dashboard-brand"><Marca size={36} /><span>FIERRO</span></div>
        <nav className="dashboard-nav" aria-label="Secciones del panel">
          {available.map(([id, label]) => <button className={["admin", "historial", "estaciones"].includes(id) ? "dashboard-desktop-destination" : ""} key={id} type="button" aria-current={vista === id ? "page" : undefined} onClick={() => onVista(id)}><PanelIcon name={id} /><span>{label}</span></button>)}
          <details className="dashboard-more" key={vista}>
            <summary className={["historial", "admin", "estaciones"].includes(vista) ? "is-active" : ""}><span aria-hidden="true">•••</span>Más</summary>
            <div>
              <button type="button" onClick={() => onVista("estaciones")} aria-current={vista === "estaciones" ? "page" : undefined}><PanelIcon name="estaciones" />Estaciones</button>
              <button type="button" onClick={() => onVista("historial")} aria-current={vista === "historial" ? "page" : undefined}><PanelIcon name="historial" />Historial</button>
              {user.is_superuser && <button type="button" onClick={() => onVista("admin")} aria-current={vista === "admin" ? "page" : undefined}><PanelIcon name="admin" />Administración</button>}
            </div>
          </details>
        </nav>
        <button type="button" className="dashboard-exit" onClick={onSalir}><PanelIcon name="salir" />Cerrar sesión</button>
      </aside>
      <div className="dashboard-workspace">
        <header className="dashboard-topbar">
          <div className="dashboard-mobile-brand"><Marca size={30} /><strong>FIERRO</strong></div>
          <div className="dashboard-context"><span>Organización</span><strong>{context}</strong></div>
          <details className="dashboard-account">
            <summary><PanelIcon name="cuenta" /><span>Cuenta</span><span aria-hidden="true">⌄</span></summary>
            <div className="dashboard-account-menu">
              <strong>{user.full_name || "Tu cuenta"}</strong>
              <span>{user.email}</span>
              <span className="muted">{user.is_superuser ? "Superusuario" : "Usuario"} · {context}</span>
              <button type="button" onClick={onSalir}>Cerrar sesión</button>
            </div>
          </details>
        </header>
        <AvisoDemo demo={demo} />
        <main id="panel-contenido" className="dashboard-main" tabIndex={-1}>
          <h1 ref={heading} tabIndex={-1}>{title}</h1>
          {children}
        </main>
      </div>
    </div>
  );
}
