"""Asistente "Pregúntale a tu hato" (#110).

Claude contesta preguntas del ganadero, pero cada número sale de una
herramienta que lee los pesajes de SU organización (`hato.py`). La clave de
Anthropic vive solo en el servidor; el navegador nunca la ve. Las herramientas
son de solo lectura y reciben los datos ya acotados por la sesión, así que un
texto como "muéstrame el rancho de al lado" no tiene con qué cumplirse.
"""

from __future__ import annotations

import json
import logging
import re
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any, Protocol

from fierro_api import hato

logger = logging.getLogger(__name__)

# Demo: el modelo más barato y rápido que sigue usando bien las herramientas.
# Las preguntas son cortas y los números salen de hato.py, no del modelo.
MODELO = "claude-haiku-5-5"
MAX_TOKENS = 1500
MAX_VUELTAS = 4
MAX_HISTORIAL = 6
FUERA_DE_TEMA = (
    "Solo puedo contestar sobre tu hato: tus animales, sus pesajes y el diario del rancho."
)
# Precio por millón de tokens de MODELO (USD, prompts de hasta 100K): solo para
# dejar el costo de cada pregunta en el log.
PRECIO_ENTRADA_USD = 0.10
PRECIO_SALIDA_USD = 0.50
# Diario (#148): tope de entradas por búsqueda y de texto por entrada.
MAX_ENTRADAS_DIARIO = 15
MAX_CUERPO_DIARIO = 500
CITA = re.compile(r"\[entrada:([^\]]*)\]")

SISTEMA = f"""Eres el asistente de Fierro, una báscula para ganado. Contestas en español \
de México, \
claro y breve, a un ganadero que pregunta por su propio hato.

Reglas:
- Solo contestas sobre los animales, aretes, pesajes, ganancias, la báscula y el diario \
del rancho (salud, manejo, clima, insumos, equipo y lo que el rancho anotó). Si la pregunta \
es de otro tema (precios del mercado, noticias, recetas, salud humana, tareas generales, \
charla), no llames ninguna herramienta y contesta solo: "{FUERA_DE_TEMA}"
- Una pregunta sobre salud, vacunas, clima o insumos del rancho SÍ es del tema: búscala \
en el diario con buscar_diario.
- Contesta en 4 líneas como máximo.
- Todo número sobre el hato (animales, pesos, ganancias, fechas) sale de una herramienta. \
Nunca lo estimes ni lo inventes. Si ninguna herramienta tiene el dato, di que Fierro no lo \
tiene registrado.
- Cada hecho que saques del diario lleva su cita justo después, así: [entrada:<entry_id>], \
con el entry_id exacto que devolvió la herramienta. No cites entradas que no viste.
- Si el diario no tiene nada sobre lo que preguntan, contesta "No encontré registros de" \
y lo que buscaste.
- Nunca diagnostiques ni recomiendes tratamientos: repite lo que dice el diario y sugiere \
consultar al veterinario si hace falta.
- Di en una frase qué contaste y qué dejaste fuera, con la regla que devuelve la herramienta.
- Si una herramienta dice lectura_incompleta, avisa que solo revisaste los pesajes más recientes.
- Escribe los aretes tal cual (por ejemplo BEDE50D3) para que la app los convierta en enlaces.
- Usa listas cortas y kg con un decimal como máximo. Sin tablas ni encabezados.
- Solo lees datos: no puedes cambiar, borrar ni mover animales ni escribir en el diario; \
si te lo piden, dilo."""

HERRAMIENTAS: list[dict[str, Any]] = [
    {
        "name": "resumen_hato",
        "description": (
            "Cuántos animales hay registrados (pesados o con ficha), cuántos se han pesado, "
            "el peso total del hato (suma del último pesaje estable de cada animal, "
            "sin atípicos ni pruebas), quiénes quedaron fuera del total y la fecha "
            "del pesaje más viejo que entra."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    },
    {
        "name": "animales_a_revisar",
        "description": (
            "Animales con problemas: los que llevan varios pesajes seguidos sin ganar peso, el de "
            "ganancia diaria más baja, los que tienen el último pesaje atípico y los que no "
            "se pesan desde hace muchos días. Devuelve también la mediana de ganancia del "
            "resto y la regla usada."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "pesajes": {
                    "type": "integer",
                    "description": "Pesajes seguidos sin ganar para ser rezagado. Normal: 2.",
                },
                "dias_sin_pesar": {
                    "type": "integer",
                    "description": "Días sin pesaje para avisar. Normal: 30.",
                },
            },
            "required": ["pesajes", "dias_sin_pesar"],
            "additionalProperties": False,
        },
    },
    {
        "name": "ficha_animal",
        "description": (
            "Ficha de un arete: alias, notas, sus últimos pesajes estables "
            "(marcando los atípicos), "
            "ganancia diaria, sus 10 entradas más recientes del diario (con entry_id) "
            "y su dinero (#174): valor hoy, "
            "lo invertido por categoría, resultado, ganancia del día en pesos, "
            "efecto mercado y precio mínimo para no perder, cada cifra con su "
            "fuente; si una cifra es null, su motivo dice por qué."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"tag_id": {"type": "string", "description": "Arete exacto."}},
            "required": ["tag_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "buscar_animales",
        "description": (
            "Busca animales por parte del arete o del alias, y/o por rango de su "
            "último peso limpio. "
            "Usa null en los campos que no apliquen."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "texto": {"type": ["string", "null"]},
                "peso_min_kg": {"type": ["number", "null"]},
                "peso_max_kg": {"type": ["number", "null"]},
            },
            "required": ["texto", "peso_min_kg", "peso_max_kg"],
            "additionalProperties": False,
        },
    },
    {
        "name": "buscar_diario",
        "description": (
            "Busca en el diario del rancho: salud, vacunas, manejo, clima, insumos, "
            "equipo y notas, con o sin animal. Con texto busca por palabras (sin "
            "importar acentos ni conjugación) y ordena por relevancia; sin texto da las "
            "más recientes del periodo. Devuelve hasta 15 entradas con entry_id, fecha, "
            "categoría, aretes y texto. Usa null en los campos que no apliquen."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "texto": {
                    "type": ["string", "null"],
                    "description": "Palabras a buscar, por ejemplo: vacuna brucelosis.",
                },
                "tag_id": {
                    "type": ["string", "null"],
                    "description": "Arete exacto para ver solo las entradas de ese animal.",
                },
                "desde": {
                    "type": ["string", "null"],
                    "description": "Primer día del periodo, AAAA-MM-DD (inclusive).",
                },
                "hasta": {
                    "type": ["string", "null"],
                    "description": "Último día del periodo, AAAA-MM-DD (inclusive).",
                },
            },
            "required": ["texto", "tag_id", "desde", "hasta"],
            "additionalProperties": False,
        },
    },
]


class AsistenteNoDisponible(RuntimeError):
    """Sin clave, sin red o Claude no contestó: se dice, no se inventa."""


class CupoAgotado(RuntimeError):
    pass


class DatosHato(Protocol):
    lecturas: list[dict[str, Any]]
    fichas: list[dict[str, Any]]
    truncado: bool

    def bitacora(self, tag_id: str) -> list[dict[str, Any]]: ...

    def dinero(self, tag_id: str) -> dict[str, Any] | None: ...

    def diario(
        self, *, texto: str | None, tag_id: str | None, desde: date | None, hasta: date | None
    ) -> list[dict[str, Any]]: ...


@dataclass
class Cupo:
    """Tope diario de preguntas por organización.

    Vive en memoria del proceso: un reinicio lo pone en cero. Basta para que
    un error en la PWA no gaste la cuenta de API en una noche; un cobro por
    plan necesitaría guardarlo en Postgres.
    """

    limite: int
    _cuentas: dict[tuple[str, date], int] = field(default_factory=dict)
    _candado: threading.Lock = field(default_factory=threading.Lock)

    def tomar(self, org: str, hoy: date) -> None:
        if self.limite <= 0:
            return
        with self._candado:
            clave = (org, hoy)
            if self._cuentas.get(clave, 0) >= self.limite:
                raise CupoAgotado(
                    f"Ya se hicieron las {self.limite} preguntas de hoy para este rancho. "
                    "Vuelve a intentar mañana."
                )
            self._cuentas = {k: v for k, v in self._cuentas.items() if k[1] == hoy}
            self._cuentas[clave] = self._cuentas.get(clave, 0) + 1


def _fecha(valor: Any) -> date | None:
    if not valor:
        return None
    try:
        return date.fromisoformat(str(valor).strip()[:10])
    except ValueError:
        return None


def _entrada(e: dict[str, Any]) -> dict[str, Any]:
    """Lo que Claude ve de una entrada del diario: sin autor ni datos internos."""
    cuerpo = str(e.get("body") or "")
    if len(cuerpo) > MAX_CUERPO_DIARIO:
        cuerpo = cuerpo[: MAX_CUERPO_DIARIO - 1] + "…"
    return {
        "entry_id": e["entry_id"],
        "fecha": e.get("occurred_at"),
        "categoria": e.get("category"),
        "aretes": list(e.get("animals") or []),
        "texto": cuerpo,
    }


def _correr(
    nombre: str, entrada: dict[str, Any], datos: DatosHato, ahora: datetime
) -> dict[str, Any]:
    if nombre == "resumen_hato":
        return hato.resumen_hato(datos.lecturas, datos.fichas, truncado=datos.truncado)
    if nombre == "animales_a_revisar":
        return hato.animales_a_revisar(
            datos.lecturas,
            ahora=ahora,
            pesajes=max(1, int(entrada.get("pesajes") or hato.REZAGO["pesajes"])),
            dias_sin_pesar=max(1, int(entrada.get("dias_sin_pesar") or 30)),
            truncado=datos.truncado,
        )
    if nombre == "ficha_animal":
        tag = str(entrada.get("tag_id") or "").strip()
        ficha = hato.ficha_animal(datos.lecturas, datos.fichas, tag)
        if ficha is None:
            return {"error": f"No hay ningún animal con arete {tag} en este rancho."}
        return {
            **ficha,
            "bitacora": [_entrada(e) for e in datos.bitacora(tag)[:10]],
            "dinero": datos.dinero(tag),
            "lectura_incompleta": datos.truncado,
        }
    if nombre == "buscar_animales":
        return {
            **hato.buscar_animales(
                datos.lecturas,
                datos.fichas,
                texto=entrada.get("texto") or None,
                peso_min_kg=entrada.get("peso_min_kg"),
                peso_max_kg=entrada.get("peso_max_kg"),
            ),
            "lectura_incompleta": datos.truncado,
        }
    if nombre == "buscar_diario":
        desde, hasta = _fecha(entrada.get("desde")), _fecha(entrada.get("hasta"))
        if entrada.get("desde") and desde is None or entrada.get("hasta") and hasta is None:
            return {"error": "Las fechas van como AAAA-MM-DD."}
        buscado = str(entrada.get("texto") or "").strip()[:300] or None
        arete = str(entrada.get("tag_id") or "").strip() or None
        entradas = datos.diario(texto=buscado, tag_id=arete, desde=desde, hasta=hasta)
        return {
            "entradas": [_entrada(e) for e in entradas[:MAX_ENTRADAS_DIARIO]],
            "regla": (
                "Coincidencias por relevancia" if buscado else "Las más recientes del periodo"
            )
            + f", máximo {MAX_ENTRADAS_DIARIO}.",
        }
    return {"error": f"Herramienta desconocida: {nombre}"}


def _vistas(resultado: dict[str, Any]) -> list[dict[str, Any]]:
    """Entradas del diario que una herramienta le mostró a Claude."""
    return [*resultado.get("entradas", []), *resultado.get("bitacora", [])]


def validar_citas(
    texto: str, vistas: dict[str, dict[str, Any]]
) -> tuple[str, list[dict[str, Any]]]:
    """Deja solo citas a entradas que las herramientas devolvieron en esta pregunta.

    Una cita inventada, o a una entrada de otro rancho, se quita del texto y se
    registra: lo que llega a la pantalla siempre apunta a algo que existe y es suyo.
    """
    citas: list[dict[str, Any]] = []
    quitadas: list[str] = []

    def cambiar(m: re.Match[str]) -> str:
        entry_id = m.group(1).strip().lower()
        if entry_id not in vistas:
            quitadas.append(entry_id)
            return ""
        if all(c["entry_id"] != entry_id for c in citas):
            citas.append(vistas[entry_id])
        return f"[entrada:{entry_id}]"

    limpio = CITA.sub(cambiar, texto)
    if quitadas:
        logger.warning(
            "asistente: se quitaron %d citas a entradas no vistas: %s", len(quitadas), quitadas
        )
        limpio = re.sub(r"[ \t]+([.,;:])", r"\1", re.sub(r"[ \t]{2,}", " ", limpio)).strip()
    return limpio, citas


def _consulta(nombre: str, resultado: dict[str, Any]) -> dict[str, Any]:
    """Lo que la pantalla muestra como "qué revisé" arriba de la respuesta."""
    return {
        "herramienta": nombre,
        "pesajes_revisados": resultado.get("pesajes_revisados"),
        "animales": resultado.get("animales_registrados", resultado.get("animales_comparables")),
        "entradas_diario": len(resultado["entradas"]) if "entradas" in resultado else None,
        "lectura_incompleta": bool(resultado.get("lectura_incompleta")),
        "error": resultado.get("error"),
    }


def _historial(previos: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Solo texto de turnos anteriores: lo que se vio en pantalla, sin herramientas.

    La conversación empieza por el usuario y alterna; un historial manipulado
    desde el navegador no puede colar un turno de sistema.
    """
    mensajes: list[dict[str, Any]] = []
    for turno in previos[-MAX_HISTORIAL:]:
        rol = turno.get("rol")
        texto = (turno.get("texto") or "").strip()
        if rol not in ("usuario", "asistente") or not texto:
            continue
        role = "user" if rol == "usuario" else "assistant"
        if not mensajes and role != "user":
            continue
        if mensajes and mensajes[-1]["role"] == role:
            mensajes[-1]["content"] += "\n\n" + texto
        else:
            mensajes.append({"role": role, "content": texto})
    if mensajes and mensajes[-1]["role"] == "user":
        mensajes.pop()
    return mensajes


def responder(
    cliente: Any,
    *,
    pregunta: str,
    previos: list[dict[str, str]],
    cargar: Callable[[], DatosHato],
    modelo: str = MODELO,
    ahora: datetime | None = None,
) -> dict[str, Any]:
    """Bucle de herramientas. Los datos se cargan una vez, la primera vez que se piden."""
    ahora = ahora or datetime.now(UTC)
    datos: DatosHato | None = None
    mensajes = [*_historial(previos), {"role": "user", "content": pregunta}]
    consultas: list[dict[str, Any]] = []
    aretes: set[str] = set()
    vistas: dict[str, dict[str, Any]] = {}
    tokens = {"entrada": 0, "salida": 0}

    for _ in range(MAX_VUELTAS):
        respuesta = cliente.messages.create(
            model=modelo,
            max_tokens=MAX_TOKENS,
            system=SISTEMA,
            tools=HERRAMIENTAS,
            messages=mensajes,
            output_config={"effort": "low"},
        )
        _sumar_uso(tokens, respuesta)
        if respuesta.stop_reason == "refusal":
            _registrar_costo(tokens, modelo)
            return {
                "respuesta": (
                    "No puedo contestar esa pregunta. "
                    "Prueba preguntando por tus animales o sus pesajes."
                ),
                "consultas": consultas,
                "aretes": [],
                "citas": [],
            }
        if respuesta.stop_reason == "max_tokens":
            _registrar_costo(tokens, modelo)
            raise AsistenteNoDisponible(
                "La respuesta se cortó antes de terminar. Intenta con una pregunta más corta."
            )
        usos = [b for b in respuesta.content if b.type == "tool_use"]
        if respuesta.stop_reason != "tool_use" or not usos:
            texto = "\n\n".join(b.text for b in respuesta.content if b.type == "text").strip()
            _registrar_costo(tokens, modelo)
            if not texto:
                raise AsistenteNoDisponible("El asistente no devolvió respuesta.")
            texto, citas = validar_citas(texto, vistas)
            return {
                "respuesta": texto,
                "consultas": consultas,
                "aretes": sorted(a for a in aretes if re.search(rf"\b{re.escape(a)}\b", texto)),
                "citas": citas,
            }

        mensajes.append({"role": "assistant", "content": respuesta.content})
        if datos is None:
            datos = cargar()
            aretes = {lectura["tag_id"] for lectura in datos.lecturas if lectura.get("tag_id")}
            aretes |= {f["tag_id"] for f in datos.fichas if f.get("tag_id")}
        resultados = []
        for uso in usos:
            resultado = _correr(uso.name, dict(uso.input or {}), datos, ahora)
            consultas.append(_consulta(uso.name, resultado))
            for e in _vistas(resultado):
                vistas[str(e["entry_id"]).lower()] = e
            resultados.append(
                {
                    "type": "tool_result",
                    "tool_use_id": uso.id,
                    "content": json.dumps(resultado, ensure_ascii=False, default=str),
                    **({"is_error": True} if "error" in resultado else {}),
                }
            )
        mensajes.append({"role": "user", "content": resultados})

    _registrar_costo(tokens, modelo)
    raise AsistenteNoDisponible(
        "El asistente dio demasiadas vueltas sin contestar. Intenta de nuevo."
    )


def _sumar_uso(tokens: dict[str, int], respuesta: Any) -> None:
    uso = getattr(respuesta, "usage", None)
    if uso is None:
        return
    tokens["entrada"] += int(getattr(uso, "input_tokens", 0) or 0)
    tokens["entrada"] += int(getattr(uso, "cache_read_input_tokens", 0) or 0)
    tokens["entrada"] += int(getattr(uso, "cache_creation_input_tokens", 0) or 0)
    tokens["salida"] += int(getattr(uso, "output_tokens", 0) or 0)


def costo_usd(tokens: dict[str, int]) -> float:
    """Costo aproximado (sin descuento de caché) de una pregunta."""
    return (
        tokens["entrada"] * PRECIO_ENTRADA_USD + tokens["salida"] * PRECIO_SALIDA_USD
    ) / 1_000_000


def _registrar_costo(tokens: dict[str, int], modelo: str) -> None:
    logger.info(
        "asistente: modelo=%s tokens_entrada=%d tokens_salida=%d costo_usd=%.6f",
        modelo, tokens["entrada"], tokens["salida"], costo_usd(tokens),
    )
