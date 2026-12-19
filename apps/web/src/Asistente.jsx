import { useState } from "react";
import { apiFetch } from "./auth.js";
import { numerarCitas, partirCitas } from "./citas.js";
import "./asistente.css";
import { journalQuestion } from "./journal.js";

const SUGERIDAS = [
  "¿Qué vaca tiene problemas?",
  "¿Cuántas vacas tengo registradas?",
  "¿Cuál es el peso total hasta hoy?",
  "¿A cuáles vacuné este mes?",
];

function Chips({ consultas }) {
  if (!consultas || consultas.length === 0) return null;

  let animales = null;
  let pesajes = null;
  let incompleta = false;

  for (const c of consultas) {
    if (c.animales != null) {
      animales = animales == null ? c.animales : Math.max(animales, c.animales);
    }
    if (c.pesajes_revisados != null) {
      pesajes = pesajes == null ? c.pesajes_revisados : Math.max(pesajes, c.pesajes_revisados);
    }
    if (c.lectura_incompleta) {
      incompleta = true;
    }
  }

  if (animales == null && pesajes == null && !incompleta) return null;

  return (
    <div className="asistente-chips" aria-label="Datos revisados">
      {animales != null && <span className="asistente-chip">Revisé {animales} animales</span>}
      {pesajes != null && <span className="asistente-chip">{pesajes} pesajes</span>}
      {incompleta && (
        <span className="asistente-chip asistente-chip-incompleta">Solo pesajes recientes</span>
      )}
    </div>
  );
}

function enlazarAretes(linea, aretes, onAbrir) {
  const validos = (aretes || []).filter(Boolean);
  if (validos.length === 0 || !onAbrir) return linea;

  const ordenados = [...new Set(validos)].sort((a, b) => b.length - a.length);
  const patron = new RegExp(
    `(${ordenados.map((a) => a.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`,
    "g",
  );
  const conjunto = new Set(ordenados);

  return linea.split(patron).map((parte, indice) =>
    conjunto.has(parte) ? (
      <button
        key={indice}
        type="button"
        className="asistente-arete"
        onClick={() => onAbrir(parte)}
      >
        {parte}
      </button>
    ) : (
      parte
    ),
  );
}

// Cada [entrada:…] se vuelve un [n] que lleva a su fuente, debajo de la respuesta.
function enlazar(linea, aretes, onAbrir, numeros, prefijo) {
  return partirCitas(linea, numeros).map((parte, indice) =>
    parte.cita ? (
      <sup key={indice} className="asistente-cita">
        <a href={`#${prefijo}-${parte.numero}`} aria-label={`Fuente ${parte.numero}`}>
          [{parte.numero}]
        </a>
      </sup>
    ) : (
      <span key={indice}>{enlazarAretes(parte.texto, aretes, onAbrir)}</span>
    ),
  );
}

const FECHA = new Intl.DateTimeFormat("es-MX", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});

function Fuentes({ citas, numeros, prefijo, onAbrir }) {
  if (!citas || citas.length === 0) return null;
  return (
    <ol className="asistente-fuentes" aria-label="Fuentes del diario">
      {citas.map((cita) => (
        <li key={cita.entry_id} id={`${prefijo}-${numeros.get(cita.entry_id)}`}>
          <span className="asistente-fuente-meta">
            {cita.fecha ? FECHA.format(new Date(cita.fecha)) : ""} · {cita.categoria}
            {(cita.aretes || []).map((arete) =>
              onAbrir ? (
                <button
                  key={arete}
                  type="button"
                  className="asistente-arete"
                  onClick={() => onAbrir(arete)}
                >
                  {arete}
                </button>
              ) : (
                <span key={arete}> {arete}</span>
              ),
            )}
          </span>
          <span className="asistente-fuente-texto">{cita.texto}</span>
        </li>
      ))}
    </ol>
  );
}

function CuerpoRespuesta({ texto, aretes, citas, onAbrir, prefijo }) {
  const numeros = numerarCitas(citas);
  const lineas = (texto || "").split("\n");
  const bloques = [];
  let listaActual = null;

  for (let i = 0; i < lineas.length; i += 1) {
    const linea = lineas[i];
    if (linea.startsWith("- ")) {
      if (!listaActual) {
        listaActual = [];
        bloques.push({ tipo: "ul", items: listaActual, key: i });
      }
      listaActual.push(linea.slice(2));
    } else {
      listaActual = null;
      if (linea.trim() !== "") {
        bloques.push({ tipo: "p", texto: linea, key: i });
      }
    }
  }

  return (
    <div className="asistente-cuerpo">
      {bloques.map((bloque) =>
        bloque.tipo === "ul" ? (
          <ul key={bloque.key} className="asistente-lista">
            {bloque.items.map((item, j) => (
              <li key={j}>{enlazar(item, aretes, onAbrir, numeros, prefijo)}</li>
            ))}
          </ul>
        ) : (
          <p key={bloque.key}>{enlazar(bloque.texto, aretes, onAbrir, numeros, prefijo)}</p>
        ),
      )}
      <Fuentes citas={citas} numeros={numeros} prefijo={prefijo} onAbrir={onAbrir} />
    </div>
  );
}

export default function Asistente({ session, onExpired, onAbrir, context }) {
  const [turnos, setTurnos] = useState([]);
  const [pregunta, setPregunta] = useState(() => context ? journalQuestion(context) : "");
  const [esperando, setEsperando] = useState(false);
  const [error, setError] = useState(null);

  const enviar = async (textoPregunta) => {
    const limpio = (textoPregunta ?? pregunta).trim();
    if (!limpio || esperando) return;

    // La API acepta hasta 20 turnos y solo usa los últimos 10.
    const previos = turnos.slice(-6).map(({ rol, texto }) => ({ rol, texto }));
    setTurnos((actuales) => [...actuales, { rol: "usuario", texto: limpio }]);
    setPregunta("");
    setError(null);
    setEsperando(true);

    try {
      const path = context?.org ? `/v1/asistente?org=${encodeURIComponent(context.org)}` : "/v1/asistente";
      const data = await apiFetch(path, {
        session,
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pregunta: limpio, previos }),
      });
      setTurnos((actuales) => [
        ...actuales,
        {
          rol: "asistente",
          texto: data.respuesta || "",
          consultas: data.consultas || [],
          aretes: data.aretes || [],
          citas: data.citas || [],
        },
      ]);
    } catch (err) {
      if (err.unauthorized) {
        onExpired();
      } else {
        setError(err.message || "El asistente no pudo contestar. Intenta de nuevo.");
      }
    } finally {
      setEsperando(false);
    }
  };

  const alEnviarFormulario = (evento) => {
    evento.preventDefault();
    enviar(pregunta);
  };

  return (
    <section className="panel asistente" aria-label="Pregúntale a Fierro">
      <div className="asistente-encabezado">
        <h2>Pregúntale a Fierro</h2>
        <p className="muted">
          Respuestas calculadas sobre los pesajes, las fichas y el diario de tu rancho.
        </p>
      </div>

      {context && <p className="asistente-contexto">
        Desde el Diario · {context.org}{context.tag && ` · Arete ${context.tag}`}
        {context.from && ` · Desde ${context.from}`}{context.to && ` · Hasta ${context.to}`}
      </p>}

      <div className="asistente-sugeridas" role="group" aria-label="Preguntas sugeridas">
        {SUGERIDAS.map((sugerida) => (
          <button
            key={sugerida}
            type="button"
            className="asistente-sugerida"
            disabled={esperando}
            onClick={() => enviar(sugerida)}
          >
            {sugerida}
          </button>
        ))}
      </div>

      {turnos.length > 0 && (
        <ol className="asistente-hilo" aria-label="Conversación">
          {turnos.map((turno, indice) => (
            <li
              key={indice}
              className={`asistente-turno asistente-turno-${turno.rol}`}
            >
              {turno.rol === "usuario" ? (
                <div className="asistente-burbuja-usuario">
                  <p>{turno.texto}</p>
                </div>
              ) : (
                <div className="asistente-tarjeta">
                  <Chips consultas={turno.consultas} />
                  <CuerpoRespuesta
                    texto={turno.texto}
                    aretes={turno.aretes}
                    citas={turno.citas}
                    onAbrir={onAbrir}
                    prefijo={`fuente-${indice}`}
                  />
                </div>
              )}
            </li>
          ))}
        </ol>
      )}

      {esperando && (
        <p className="asistente-estado" role="status">
          Revisando tus pesajes…
        </p>
      )}

      {error && (
        <div className="asistente-alerta" role="alert">
          {error}
        </div>
      )}

      <form className="asistente-formulario" onSubmit={alEnviarFormulario}>
        <label className="campo asistente-campo">
          <span>Escribe tu pregunta</span>
          <input
            type="text"
            value={pregunta}
            onChange={(e) => setPregunta(e.target.value)}
            placeholder="Ej. ¿Qué vaca tiene problemas?"
            maxLength={300}
            disabled={esperando}
          />
        </label>
        <button
          type="submit"
          className="asistente-enviar"
          disabled={esperando || !pregunta.trim()}
        >
          Enviar
        </button>
      </form>
    </section>
  );
}
