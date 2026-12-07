// Citas del diario en las respuestas del asistente (#148).
// La API ya quitó las citas a entradas que no vio; aquí solo se numeran.

const CITA = /\[entrada:([^\]]+)\]/g;

// Número de cada entrada citada, en el orden en que aparece en `citas`.
export function numerarCitas(citas) {
  const numeros = new Map();
  (citas || []).forEach((cita) => {
    if (cita?.entry_id && !numeros.has(cita.entry_id)) {
      numeros.set(cita.entry_id, numeros.size + 1);
    }
  });
  return numeros;
}

// Parte una línea en texto y citas: [{ texto }] o [{ cita, numero }].
// Una cita que no está en `numeros` se descarta.
export function partirCitas(linea, numeros) {
  const partes = [];
  let desde = 0;
  for (const m of linea.matchAll(CITA)) {
    const antes = linea.slice(desde, m.index).replace(/\s+$/, "");
    if (antes) partes.push({ texto: antes });
    const id = m[1].trim().toLowerCase();
    if (numeros.has(id)) partes.push({ cita: id, numero: numeros.get(id) });
    desde = m.index + m[0].length;
  }
  const resto = linea.slice(desde);
  if (resto) partes.push({ texto: resto });
  return partes;
}
