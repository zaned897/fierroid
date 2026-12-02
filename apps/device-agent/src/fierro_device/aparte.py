"""Aparte en la manga (spike #97): indicar el corral según el peso, sin esperar a la nube.

Prueba de concepto. Tres reglas:

- Solo se indica **después** de que la lectura ya quedó en la outbox. Nada de aquí
  puede bloquear, alterar ni deshacer la captura: cualquier error se registra y ya.
- Sin rangos configurados no se muestra corral. Nada inventado.
- Los rangos son la última configuración recibida, guardada en un archivo JSON local
  (`FIERRO_APARTE_RANGOS`). Así funcionan sin señal. Cómo llegan ahí está en
  `docs/aparte-en-manga.md`; este módulo solo los lee.

Formato del archivo::

    {"version": 3, "corrales": [
        {"nombre": "A", "min_kg": 0, "max_kg": 250},
        {"nombre": "B", "min_kg": 250, "max_kg": 350}
    ]}

`min_kg` entra en el rango y `max_kg` no: 250.0 kg va al corral B.
"""

from __future__ import annotations

import json
import logging
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

logger = logging.getLogger("fierro_device")


@dataclass(frozen=True)
class Corral:
    nombre: str
    min_kg: float
    max_kg: float


class RangosInvalidos(ValueError):
    """La configuración de corrales no se puede aplicar tal como llegó."""


def validar_rangos(corrales: tuple[Corral, ...]) -> tuple[Corral, ...]:
    """Devuelve los corrales ordenados por peso, o falla si son ambiguos.

    Un peso nunca debe caer en dos corrales: un traslape es un error de
    configuración, no algo que la estación deba adivinar.
    """
    ordenados = tuple(sorted(corrales, key=lambda c: c.min_kg))
    for c in ordenados:
        if not c.nombre.strip():
            raise RangosInvalidos("corral sin nombre")
        if not (math.isfinite(c.min_kg) and math.isfinite(c.max_kg)):
            raise RangosInvalidos(f"corral {c.nombre}: límites no numéricos")
        if c.min_kg >= c.max_kg:
            raise RangosInvalidos(f"corral {c.nombre}: min_kg debe ser menor que max_kg")
    for anterior, siguiente in zip(ordenados, ordenados[1:], strict=False):
        if siguiente.min_kg < anterior.max_kg:
            raise RangosInvalidos(f"corrales {anterior.nombre} y {siguiente.nombre} se traslapan")
    return ordenados


def corral_para(peso_kg: float, corrales: tuple[Corral, ...]) -> Corral | None:
    """Corral que le toca a un peso, o None si no hay rangos o ningún rango lo cubre."""
    if not math.isfinite(peso_kg):
        return None
    for c in corrales:
        if c.min_kg <= peso_kg < c.max_kg:
            return c
    return None


def cargar_rangos(ruta: str) -> tuple[Corral, ...]:
    """Lee la última configuración recibida. Vacío si no hay archivo o si está mal.

    Un archivo dañado no se adivina: se registra como error y la estación sigue
    capturando sin indicar corral.
    """
    if not ruta:
        return ()
    archivo = Path(ruta)
    if not archivo.exists():
        logger.info("aparte: sin configuración de corrales (%s no existe)", ruta)
        return ()
    try:
        datos = json.loads(archivo.read_text(encoding="utf-8"))
        corrales = tuple(
            Corral(str(c["nombre"]), float(c["min_kg"]), float(c["max_kg"]))
            for c in datos["corrales"]
        )
        validados = validar_rangos(corrales)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        logger.error("aparte: configuración de corrales inválida en %s: %s", ruta, exc)
        return ()
    logger.info("aparte: %d corrales cargados (version=%s)", len(validados), datos.get("version"))
    return validados


class Indicador(Protocol):
    """Lo que la manga ve. El driver real (pantalla, torreta) queda fuera del spike."""

    def mostrar(self, tag_id: str, peso_kg: float, corral: Corral | None) -> None: ...


class IndicadorLog:
    """Indicador simulado: escribe en el log lo que mostraría la manga."""

    def mostrar(self, tag_id: str, peso_kg: float, corral: Corral | None) -> None:
        if corral is None:
            logger.info("APARTE tag=%s peso=%.1f -> SIN CORRAL (fuera de rango)", tag_id, peso_kg)
        else:
            logger.info("APARTE tag=%s peso=%.1f -> CORRAL %s", tag_id, peso_kg, corral.nombre)


def indicar(
    indicador: Indicador, corrales: tuple[Corral, ...], tag_id: str, peso_kg: float
) -> Corral | None:
    """Calcula y muestra el corral. Nunca lanza: la lectura ya está guardada."""
    if not corrales:
        return None
    try:
        corral = corral_para(peso_kg, corrales)
        indicador.mostrar(tag_id, peso_kg, corral)
        return corral
    except Exception:
        logger.exception("aparte: falló el indicador; la lectura ya estaba guardada")
        return None
