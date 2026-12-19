"""Evaluación del asistente con el diario (#148).

Siembra el corpus de #147 en una organización nueva de Postgres, hace las 15
preguntas de `diario.json` y califica cada respuesta:

- correcta: cita la entrada esperada (o, si no hay, dice "No encontré registros de"),
- toda cita apunta a una entrada de esa organización.

En CI corre con un cliente falso (`test_diario_eval.py`). Con el modelo real, a mano:

    FIERRO_TEST_PG_DSN=postgresql://fierro:fierro@localhost:5432/fierro \\
    ANTHROPIC_API_KEY=... python apps/api/tests/evals/diario_eval.py

Gasta ~15 preguntas de Haiku (centavos de dólar). La salida va al PR.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any
from uuid import uuid4

AQUI = Path(__file__).parent
CORPUS = json.loads((AQUI.parent / "fixtures/journal_search.json").read_text("utf-8"))
EVAL = json.loads((AQUI / "diario.json").read_text("utf-8"))
SIN_REGISTROS = "No encontré registros de"


@dataclass
class Rancho:
    org: str
    ids: dict[str, str]  # clave del corpus -> entry_id


def sembrar(dsn: str, org: str | None = None) -> Rancho:
    """Organización nueva con las 30 entradas del corpus y las vacas pinta y colorada."""
    import psycopg
    from fierro_api.auth import create_user
    from fierro_api.migrate import apply_migrations

    apply_migrations(dsn)
    org = org or f"eval148-{uuid4().hex[:10]}"
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO organizations(slug,name) VALUES (%s,%s)", (org, org))
    create_user(dsn, email=f"{org}@example.test", org_slug=org)
    ids: dict[str, str] = {}
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT u.id,u.org_id FROM users u WHERE u.email=%s", (f"{org}@example.test",)
        )
        user_id, org_id = cur.fetchone()
        animales = {}
        for tag in ("pinta", "colorada"):
            cur.execute(
                "INSERT INTO animals(org_id,tag_id,alias) VALUES (%s,%s,%s) RETURNING id",
                (org_id, tag, f"La {tag.title()}"),
            )
            animales[tag] = cur.fetchone()[0]
        for nota in CORPUS["entries"]:
            entry_id = uuid4()
            ids[nota["key"]] = str(entry_id)
            cur.execute(
                "INSERT INTO journal_entries(entry_id,org_id,author_id,occurred_at,category,body)"
                " VALUES (%s,%s,%s,%s,%s,%s)",
                (entry_id, org_id, user_id, nota["occurred_at"], nota["category"], nota["body"]),
            )
            for tag in nota["animals"]:
                cur.execute(
                    "INSERT INTO journal_entry_animals(entry_id,animal_id,org_id) "
                    "VALUES (%s,%s,%s)",
                    (entry_id, animales[tag], org_id),
                )
    return Rancho(org=org, ids=ids)


def borrar(dsn: str, org: str) -> None:
    import psycopg

    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("SELECT id FROM organizations WHERE slug=%s", (org,))
        fila = cur.fetchone()
        if fila is None:
            return
        cur.execute("DELETE FROM journal_entries WHERE org_id=%s", (fila[0],))
        cur.execute("DELETE FROM animals WHERE org_id=%s", (fila[0],))
        cur.execute("DELETE FROM users WHERE org_id=%s", (fila[0],))
        cur.execute("DELETE FROM organizations WHERE id=%s", (fila[0],))


class DatosDiario:
    """El mismo acceso al diario que `_DatosHato` de main.py, sin pesajes."""

    truncado = False

    def __init__(self, dsn: str, org: str) -> None:
        self.dsn, self.org = dsn, org
        self.lecturas: list[dict[str, Any]] = []
        self.fichas: list[dict[str, Any]] = []

    def bitacora(self, tag_id: str) -> list[dict[str, Any]]:
        from fierro_api import journal

        return journal.list_entries(self.dsn, org=self.org, tag=tag_id, limit=10, before=None)

    def dinero(self, tag_id: str) -> dict[str, Any] | None:
        return None

    def diario(
        self, *, texto: str | None, tag_id: str | None, desde: date | None, hasta: date | None
    ) -> list[dict[str, Any]]:
        from fierro_api import asistente, journal

        return journal.for_assistant(
            self.dsn, org=self.org, query=texto, tag=tag_id, desde=desde, hasta=hasta,
            limit=asistente.MAX_ENTRADAS_DIARIO,
        )


def calificar(caso: dict[str, Any], resultado: dict[str, Any], rancho: Rancho) -> dict[str, Any]:
    propias = set(rancho.ids.values())
    citadas = [c["entry_id"] for c in resultado.get("citas", [])]
    validas = all(c in propias for c in citadas)
    esperada = caso["esperada"]
    if esperada is None:
        correcta = SIN_REGISTROS.lower() in resultado["respuesta"].lower() and not citadas
    else:
        correcta = rancho.ids[esperada] in citadas
    return {"pregunta": caso["pregunta"], "correcta": correcta and validas,
            "citas_validas": validas, "respuesta": resultado["respuesta"]}


def correr(cliente: Any, dsn: str, rancho: Rancho) -> list[dict[str, Any]]:
    from fierro_api import asistente

    filas = []
    for caso in EVAL["preguntas"]:
        resultado = asistente.responder(
            cliente, pregunta=caso["pregunta"], previos=[],
            cargar=lambda: DatosDiario(dsn, rancho.org),
        )
        filas.append(calificar(caso, resultado, rancho))
    return filas


def main() -> int:
    import logging

    import anthropic

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    dsn = os.environ["FIERRO_TEST_PG_DSN"]
    rancho = sembrar(dsn)
    try:
        filas = correr(anthropic.Anthropic(timeout=90.0), dsn, rancho)
    finally:
        borrar(dsn, rancho.org)
    for i, fila in enumerate(filas, 1):
        marca = "OK " if fila["correcta"] else "MAL"
        print(f"{i:2}. [{marca}] {fila['pregunta']}\n      {fila['respuesta']}")
    bien = sum(f["correcta"] for f in filas)
    print(f"\n{bien} de {len(filas)} correctas (meta: 13).")
    return 0 if bien >= 13 else 1


if __name__ == "__main__":
    sys.exit(main())
