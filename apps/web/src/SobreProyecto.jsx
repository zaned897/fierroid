import "./sobre-proyecto.css";

/**
 * Sobre el proyecto (#128): quiénes somos, la relación con BiTelemetric, el
 * estado del prototipo y cómo contactarnos. Es la página pública: aquí sólo
 * va lo que existe hoy. El contacto es el público de BiTelemetric
 * (bitelemetric.com, pie de página); si cambia, se corrige aquí.
 */
const BLOQUES = [
  {
    id: "quienes",
    titulo: "Quiénes somos",
    texto:
      "Un equipo pequeño de ingeniería mecánica y electrónica. Diseñamos la estación de pesaje, su gabinete y su montaje en la manga, y el software que lleva cada pesaje del corral a tu celular.",
  },
  {
    id: "bitelemetric",
    titulo: "Con BiTelemetric",
    texto:
      "Fierro se desarrolla con BiTelemetric, empresa de hardware y software a la medida de Guadalupe, Zacatecas, que trabaja en IoT, telemetría y agricultura de precisión.",
  },
  {
    id: "prototipo",
    titulo: "Estado del prototipo",
    texto:
      "La estación está en etapa de prototipo y en pruebas. Lee el arete, toma el peso estable, guarda cada pesaje en el equipo y lo envía cuando hay señal. Por eso el acceso es, por ahora, por lista de espera.",
  },
];

export default function SobreProyecto() {
  return (
    <section className="bloque home-sobre" id="sobre-el-proyecto" aria-labelledby="sobre-titulo" data-revelar>
      <div className="home-sobre-contenido">
        <h2 id="sobre-titulo">Sobre el proyecto</h2>
        <p className="home-sobre-intro">Quién está detrás de Fierro y en qué punto va.</p>

        <ul className="home-sobre-lista">
          {BLOQUES.map(({ id, titulo, texto }) => (
            <li className="home-sobre-bloque" key={id}>
              <h3>{titulo}</h3>
              <p>{texto}</p>
            </li>
          ))}
        </ul>

        <div className="home-sobre-contacto">
          <h3>Contacto</h3>
          <p>Escríbenos para dudas, pruebas en tu rancho o colaboración.</p>
          <ul>
            <li>
              <a href="mailto:info@bitelemetric.com">info@bitelemetric.com</a>
            </li>
            <li>
              <a href="https://wa.me/524921138883" target="_blank" rel="noopener noreferrer">
                WhatsApp +52 492 113 8883
              </a>
            </li>
            <li>
              <a href="#lista-espera">Unirme a la lista de espera</a>
            </li>
          </ul>
        </div>
      </div>
    </section>
  );
}
