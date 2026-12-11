import BarraHome from "./BarraHome.jsx";
import HomeIcon from "./icons/HomeIcon.jsx";
import ListaEspera from "./ListaEspera.jsx";
import { PieHome } from "./PreguntasAcceso.jsx";
import Secciones from "./Secciones.jsx";
import VistaPesajesDemo from "./VistaPesajesDemo.jsx";
import "./home-animaciones.css";
import "./home-barra.css";

export default function Home({ onEntrar }) {
  return (
    <div className="home-publica">
      <a className="home-saltar" href="#contenido-home">
        Saltar al contenido
      </a>
      <BarraHome onEntrar={onEntrar} />

      <main id="contenido-home" tabIndex={-1}>
        {/* Dirección 1 aprobada en #153: el campo a sangre ocupa la primera
            pantalla; título, una frase y la acción abajo a la izquierda, la
            vista de ejemplo abajo a la derecha (arriba en celular). */}
        <section className="home-portada" aria-labelledby="home-titulo">
          <img
            className="home-portada-foto"
            src="/img/home-paisaje-ia.webp"
            srcSet="/img/home-paisaje-ia-800.webp 800w, /img/home-paisaje-ia.webp 1536w"
            sizes="100vw"
            width="1536"
            height="1024"
            alt=""
            fetchPriority="high"
          />
          <div className="home-portada-principal">
            <div className="home-portada-contenido">
              <h1 id="home-titulo">El peso de tu ganado, siempre a la mano.</h1>
              <p className="home-descripcion">
                Registra en el corral. Consulta desde tu celular.
              </p>
              <div className="home-acciones">
                <a className="home-entrar" href="#lista-espera">
                  Unirme a la lista <span aria-hidden="true">→</span>
                </a>
              </div>
            </div>
            <div className="home-portada-vista">
              <VistaPesajesDemo />
            </div>
          </div>
        </section>
        {/* Los sellos salieron de la portada: abren la sección siguiente. */}
        <ul className="home-sellos" aria-label="Lo que distingue a Fierro">
          <li><HomeIcon tipo="sin-senal" />Funciona sin señal</li>
          <li><HomeIcon tipo="guardado" />Ningún pesaje se pierde</li>
          <li><HomeIcon tipo="bandera" />Lecturas dudosas, marcadas</li>
        </ul>
        <Secciones />
        <ListaEspera onEntrar={onEntrar} />
      </main>
      <PieHome onEntrar={onEntrar} />
    </div>
  );
}
