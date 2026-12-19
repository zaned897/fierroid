"""Resumen sin LIMIT, con una instantanea de todas las capturas del alcance."""
from datetime import UTC, datetime
from typing import Any

from pydantic import AwareDatetime, BaseModel

from fierro_api.animals import _org_id
from fierro_api.hato import resumen_panel


class HatoPeso(BaseModel):
    event_id: str
    captured_at: AwareDatetime
    weight_kg: float | None
    device_id: str


class HatoCaptura(HatoPeso):
    tag_id: str


class HatoAnimal(BaseModel):
    tag_id: str
    lecturas: int
    pesos_validos: int
    ultimo: HatoPeso | None
    anterior: HatoPeso | None
    variacion_kg: float | None


class HatoResumen(BaseModel):
    org: str
    desde: AwareDatetime | None
    hasta: AwareDatetime | None
    corte: AwareDatetime
    incluye_pruebas: bool
    animales_con_lecturas: int
    lecturas: int
    ultima_captura: HatoCaptura | None
    animales: list[HatoAnimal]
    regla: str


def consultar(dsn: str, *, org: str, desde: datetime | None, hasta: datetime | None,
              incluir_pruebas: bool) -> dict[str, Any]:
    import psycopg
    from psycopg.rows import dict_row

    corte = datetime.now(UTC)
    with psycopg.connect(dsn, row_factory=dict_row) as conn, conn.cursor() as cur:
        org_id = _org_id(cur, org)
        cur.execute(
            """SELECT r.event_id, r.tag_id, r.device_id, r.weight_kg,
                      r.captured_at, r.stable, r.source
               FROM readings r JOIN devices d ON d.device_id=r.device_id
               JOIN ranches ra ON ra.id=d.ranch_id
               WHERE ra.org_id=%s AND r.received_at<=%s AND r.captured_at<=%s
                 AND (%s::timestamptz IS NULL OR r.captured_at>=%s)
                 AND (%s::timestamptz IS NULL OR r.captured_at<=%s)""",
            (org_id, corte, corte, desde, desde, hasta, hasta),
        )
        filas = [{**r, "captured_at": r["captured_at"].isoformat()} for r in cur.fetchall()]
    return {"org": org, "desde": desde, "hasta": hasta, "corte": corte,
            "incluye_pruebas": incluir_pruebas,
            **resumen_panel(filas, incluir_pruebas=incluir_pruebas)}
