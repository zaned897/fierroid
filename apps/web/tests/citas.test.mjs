import assert from "node:assert/strict";
import test from "node:test";
import { numerarCitas, partirCitas } from "../src/citas.js";

const A = "11111111-1111-4111-8111-111111111111";
const B = "22222222-2222-4222-8222-222222222222";

test("numera las citas en orden y sin repetir", () => {
  const numeros = numerarCitas([{ entry_id: A }, { entry_id: B }, { entry_id: A }]);
  assert.deepEqual([...numeros], [[A, 1], [B, 2]]);
});

test("parte la línea en texto y citas numeradas", () => {
  const numeros = numerarCitas([{ entry_id: A }, { entry_id: B }]);
  assert.deepEqual(partirCitas(`Cojera [entrada:${A}] y vacuna [entrada:${B}].`, numeros), [
    { texto: "Cojera" },
    { cita: A, numero: 1 },
    { texto: " y vacuna" },
    { cita: B, numero: 2 },
    { texto: "." },
  ]);
});

test("descarta citas que la API no devolvió", () => {
  const numeros = numerarCitas([{ entry_id: A }]);
  assert.deepEqual(partirCitas("Algo [entrada:otra].", numeros), [
    { texto: "Algo" },
    { texto: "." },
  ]);
});

test("sin citas deja la línea igual", () => {
  assert.deepEqual(partirCitas("Hay 3 animales.", new Map()), [{ texto: "Hay 3 animales." }]);
});
